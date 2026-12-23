#!/usr/bin/env bash
# git-delta-manifest.sh — ingest a moving git repository into an llm-wiki topic
# BY REFERENCE: one immutable manifest per run, no file bodies copied.
#
#   git-delta-manifest.sh <wiki-root> <collection> <repo-url|repo-path> [ref] [pathspec...]
#
# First run  -> baseline manifest: every path with its blob SHA (same shape as
#               `/wiki:ingest-collection --adapter git --manifest-only`).
# Later runs -> delta manifest: only the paths that changed since the newest
#               manifest of the collection. The checkpoint ("last ingested
#               commit") is that manifest's `revision:`; there is no state file.
# Prints the new manifest path on stdout, or nothing when already up to date.
# BASELINE=1 forces a new baseline. LLM_WIKI_MIRRORS overrides the mirror dir.
set -euo pipefail
[ $# -ge 3 ] || { sed -n '2,13p' "$0" >&2; exit 2; }
wiki=$1 coll=$2 src=$3 ref=${4:-HEAD}; shift $(( $# > 4 ? 4 : $# ))
specs=("$@")
dir=$wiki/raw/repos; mkdir -p "$dir"
today=$(date -u +%F)

# 1. Reach the repository without copying it: a local checkout is used in
#    place; a URL becomes a blobless bare mirror (commits + trees, no files).
filter=()
if git -C "$src" rev-parse --git-dir >/dev/null 2>&1; then
  repo=$src
  url=$(git -C "$repo" remote get-url origin 2>/dev/null || echo "$src")
else
  repo=${LLM_WIKI_MIRRORS:-$HOME/.cache/llm-wiki/mirrors}/$coll.git; url=$src
  if [ -d "$repo" ]; then git -C "$repo" fetch -q origin      # no --prune: keeps the pin below
  else git clone -q --mirror --filter=blob:none "$src" "$repo"; fi
  filter=(--filter=blob:none)
fi
git() { command git -C "$repo" "$@"; }
head=$(git rev-parse --verify -q "$ref^{commit}") || { echo "cannot resolve ref: $ref" >&2; exit 1; }

# 2. Checkpoint: the newest manifest of this collection (highest `seq:`).
prev=$(grep -l "^collection: \"$coll\"\$" "$dir"/*.md 2>/dev/null |
       xargs -r grep -H '^seq: ' | sort -t: -k3 -n | tail -1 | cut -d: -f1 || true)
base= seq=1
if [ -n "$prev" ]; then
  base=$(sed -n 's/^revision: "\(.*\)"$/\1/p' "$prev")
  seq=$(( $(sed -n 's/^seq: //p' "$prev") + 1 ))
  [ "$base" = "$head" ] && exit 0                       # nothing new
fi

# 3. Decide the kind. A stored base that vanished (history rewritten and
#    pruned, or a shallow clone) cannot be diffed: fall back to a new baseline.
kind=baseline note=
if [ -n "$base" ]; then
  git cat-file -e "$base^{commit}" 2>/dev/null ||
    git fetch -q ${filter[@]+"${filter[@]}"} origin "$base" 2>/dev/null || true
  if git cat-file -e "$base^{commit}" 2>/dev/null; then
    kind=delta
    if ! git merge-base --is-ancestor "$base" "$head"; then
      note="history-rewritten: base is not an ancestor of head (tree-to-tree diff still exact)"
      [ "$(git rev-parse --is-shallow-repository)" = false ] ||
        note="ancestry-unknown: shallow clone, commit list may be incomplete (tree-to-tree diff still exact)"
    fi
  else
    note="rebaseline: base $base is no longer available in the repository"
  fi
fi

# BASELINE=1 forces a fresh full listing (periodic compaction of the delta chain).
if [ -n "${BASELINE:-}" ] && [ $kind = delta ]; then kind=baseline note="rebaseline: forced"; fi

# 4. Write the manifest (to a temp file first, so a failed run leaves no
#    half-written checkpoint). Neither listing reads a single blob.
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
out=$dir/$today-$coll-$(printf %04d "$seq")-${head:0:12}.md
web=${url%.git}
{
  echo "---"
  echo "title: \"Collection: $coll @ ${head:0:12} ($kind)\""
  echo "source: \"$url\""
  echo "type: repos"
  echo "ingested: $today"
  echo "tags: [collection, collection-manifest, git, $kind-manifest]"
  if [ $kind = delta ]; then
    n=$(git rev-list --count "$base..$head")
    echo "summary: \"Delta manifest for $coll: paths changed between ${base:0:12} and ${head:0:12} ($n commits). File bodies stay in git.\""
  else
    echo "summary: \"Baseline manifest for $coll at ${head:0:12}: every selected path with its blob SHA. File bodies stay in git.\""
  fi
  echo "collection: \"$coll\""
  echo "adapter: git"
  echo "revision: \"$head\""
  [ $kind = delta ] && echo "base_revision: \"$base\""
  echo "manifest_only: true"
  echo "manifest_kind: $kind"
  echo "seq: $seq"
  [ ${#specs[@]} -eq 0 ] || echo "pathspec: \"${specs[*]}\""
  [ -n "$prev" ] && echo "supersedes: \"raw/repos/$(basename "$prev")\""
  case $web in https://*) echo "canonical_url: \"$web/tree/$head\"";; esac
  echo "fetched: $today"
  echo "---"
  echo
  echo "# Collection: $coll @ ${head:0:12} ($kind)"
  echo
  [ -n "$note" ] && printf '> %s\n\n' "$note"
  echo "Cite as \`$coll@$head:<path>\`; read with \`git show $head:<path>\`."
  echo
  if [ $kind = delta ]; then
    echo "## Commits (${base:0:12}..${head:0:12})"
    echo
    git log --no-merges --format='- `%h` %ad %s' --date=short -n 200 "$base..$head"
    echo
    echo "## Changed paths"
    echo
    echo "| Status | Path | Blob SHA | Previous path | Previous blob SHA |"
    echo "|---|---|---|---|---|"
    # -M100%: only exact renames, which are decided from SHAs alone.
    git diff-tree -r -M100% --no-commit-id --no-abbrev "$base" "$head" -- ${specs[@]+"${specs[@]}"} |
      awk -F'\t' '{ split($1, m, " "); st = substr(m[5], 1, 1)
        new = (st == "D") ? "—" : "`" m[4] "`"; old = (st == "A") ? "—" : "`" m[3] "`"
        if (st == "R") printf "| R | `%s` | %s | `%s` | %s |\n", $3, new, $2, old
        else           printf "| %s | `%s` | %s | — | %s |\n", st, $2, new, old }'
  else
    echo "## Paths"
    echo
    echo "| Path | Blob SHA |"
    echo "|---|---|"
    # Diff against the empty tree instead of ls-tree: same rows, but it
    # accepts the full pathspec syntax (globs, `:!exclude`).
    git diff-tree -r --no-commit-id --no-abbrev "$(git hash-object -t tree /dev/null)" "$head" \
        -- ${specs[@]+"${specs[@]}"} |
      awk -F'\t' '{ split($1, m, " "); printf "| `%s` | `%s` |\n", $2, m[4] }'
  fi
} > "$tmp"
mv "$tmp" "$out"; chmod 644 "$out"
# Pin the checkpoint so `git gc` keeps it even if upstream rewrites history.
git update-ref "refs/wiki/ingested/$coll" "$head" 2>/dev/null || true
echo "$out"
