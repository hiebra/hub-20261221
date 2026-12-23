#!/usr/bin/env bash
# check-citations.sh — which wiki articles cite code that has since changed?
#
#   check-citations.sh <wiki-root> <collection> <repo-path|mirror.git> [ref]
#
# Finds every `<collection>@<commit>:<path>` citation under wiki/ and compares
# the blob it pins with the blob at [ref] (default HEAD). Reads trees only.
#   current  same blob at ref            -> the claim still describes this file
#   stale    path exists, blob differs   -> re-read the file, revise the claim
#   gone     path no longer exists       -> renamed or deleted: review
#   lost     cited commit is not in the repository any more
# Exit status 1 when anything is not `current`.
set -euo pipefail
[ $# -ge 3 ] || { sed -n '2,12p' "$0" >&2; exit 2; }
wiki=$1 coll=$2 repo=$3 ref=${4:-HEAD}
head=$(git -C "$repo" rev-parse --verify -q "$ref^{commit}")
res=$(while IFS=: read -r file cite; do
  commit=${cite#*@}; commit=${commit%%:*}; path=${cite#*@*:}
  if ! old=$(git -C "$repo" rev-parse --verify -q "$commit:$path" 2>/dev/null); then state=lost
  elif ! new=$(git -C "$repo" rev-parse --verify -q "$head:$path" 2>/dev/null); then state=gone
  elif [ "$old" = "$new" ]; then state=current
  else state=stale; fi
  printf '%s\t%s\t%s\t%s\n' "$state" "${file#"$wiki"/}" "${commit:0:12}" "$path"
done < <(grep -rIoE --include='*.md' "$coll@[0-9a-f]{7,64}:[^\` )>\"]+" "$wiki/wiki" | sort -u) | sort)
[ -n "$res" ] || exit 0
printf '%s\n' "$res"
! grep -qv '^current' <<<"$res"
