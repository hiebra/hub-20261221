#!/usr/bin/env bash
# git-delta-manifest.sh — ingest a moving git repository into an llm-wiki topic
# BY REFERENCE: one small immutable pointer per run, no file bodies or listings.
#
#   git-delta-manifest.sh <wiki-root> <collection> <repo-url|repo-path> [ref] [pathspec...]
#
# First run  -> baseline pointer: `revision:`.
# Later runs -> delta pointer: `revision:`; its base is the `revision:` of the
#               pointer it supersedes. The changed paths are not stored: the
#               pointer carries the git command that lists them.
# The checkpoint ("last ingested commit") is the newest pointer's `revision:`.
# Prints the new pointer path on stdout, or nothing when no selected path changed.
# Pathspecs limit the ingest to directories or files (`src/ docs/api.md ':!src/gen/'`).
# They are remembered: omit them to keep the previous ones, pass `.` for the whole
# repository. Changing them starts a new baseline, since a delta would miss the
# unchanged files of a newly added directory.
# BASELINE=1 forces a new baseline. LLM_WIKI_MIRRORS overrides the mirror dir.
set -euo pipefail
[ $# -ge 3 ] || { sed -n '2,18p' "$0" >&2; exit 2; }
wiki=$1 coll=$2 src=$3 ref=${4:-HEAD}; shift $(( $# > 4 ? 4 : $# ))
dir=$wiki/raw/repos; mkdir -p "$dir"
today=$(date -u +%F)

# 1. Reach the repository: a local checkout is used in place; a URL becomes a
#    blobless bare mirror (commits + trees, no files).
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

# 2. Checkpoint: the newest pointer of this collection (highest `seq:`).
prev=$(grep -l "^collection: \"$coll\"\$" "$dir"/*.md 2>/dev/null |
       xargs -r grep -H '^seq: ' | sort -t: -k3 -n | tail -1 | cut -d: -f1 || true)
base= seq=1 kind=baseline note= old=()
if [ -n "$prev" ]; then
  base=$(sed -n 's/^revision: "\(.*\)"$/\1/p' "$prev")
  seq=$(( $(sed -n 's/^seq: //p' "$prev") + 1 ))
  line=$(sed -n 's/^pathspec: //p' "$prev")
  case $line in
    \[*) mapfile -t old < <(grep -o '"[^"]*"' <<<"$line" | tr -d '"') ;;
    ?*) read -ra old <<<"${line//\"/}" ;;      # format of the first version
  esac
  [ $# -gt 0 ] || set -- ${old[@]+"${old[@]}"}
fi
[ "$*" != . ] || set --

# 3. Decide the kind. A base that vanished (history rewritten and pruned)
#    cannot be diffed: fall back to a new baseline.
if [ -n "${BASELINE:-}" ]; then
  [ -z "$prev" ] || note="rebaseline: forced"
elif [ -n "$prev" ] && [ "$(printf '%s\n' "$@")" != "$(printf '%s\n' ${old[@]+"${old[@]}"})" ]; then
  note="rebaseline: pathspec changed"
elif [ -n "$base" ]; then
  git cat-file -e "$base^{commit}" 2>/dev/null ||
    git fetch -q ${filter[@]+"${filter[@]}"} origin "$base" 2>/dev/null || true
  if git cat-file -e "$base^{commit}" 2>/dev/null; then
    git diff-tree -r --quiet "$base" "$head" -- "$@" && exit 0      # nothing new
    kind=delta
    git merge-base --is-ancestor "$base" "$head" ||
      note="base is not an ancestor of head (history rewritten, or shallow clone); the diff is still exact"
  else
    note="rebaseline: base $base is no longer available in the repository"
  fi
fi

# 4. Write the pointer.
specs=; for s in "$@"; do specs+=" '$s'"; done
if [ $kind = delta ]; then
  what="changes between ${base:0:12} and ${head:0:12}"
  cmds="git diff --name-status -M100% $base $head${specs:+ --$specs}
git log --no-merges --oneline $base..$head${specs:+ --$specs}"
else
  what="repository at ${head:0:12}"
  cmds="git diff --name-only $(git hash-object -t tree /dev/null) $head${specs:+ --$specs}"
fi
out=$dir/$today-$coll-$(printf %04d "$seq")-${head:0:12}.md
{
  echo "---"
  echo "title: \"Collection: $coll @ ${head:0:12} ($kind)\""
  echo "source: \"$url\""
  echo "type: repos"
  echo "ingested: $today"
  echo "tags: [collection, collection-manifest, git, $kind-pointer]"
  echo "summary: \"Pointer to $coll: $what. Contents and path list stay in git.\""
  echo "collection: \"$coll\""
  echo "adapter: git"
  echo "revision: \"$head\""
  echo "manifest_kind: $kind"
  echo "seq: $seq"
  [ $# -eq 0 ] || { printf -v l ', "%s"' "$@"; echo "pathspec: [${l:2}]"; }
  [ -z "$prev" ] || echo "supersedes: \"raw/repos/$(basename "$prev")\""
  echo "---"
  echo
  echo "# Collection: $coll @ ${head:0:12} ($kind)"
  echo
  [ -z "$note" ] || printf '> %s\n\n' "$note"
  echo "Paths covered by this source (run inside the repository):"
  echo
  printf '```bash\n%s\n```\n\n' "$cmds"
  echo "Cite as \`$coll@$head:<path>\`; read with \`git show $head:<path>\`."
} > "$out.tmp"
mv "$out.tmp" "$out"
# Pin the checkpoint so `git gc` keeps it even if upstream rewrites history.
git update-ref "refs/wiki/ingested/$coll" "$head" 2>/dev/null || true
echo "$out"
