#!/usr/bin/env bash
# make_wiki_repo.sh: code-only repository with one commit per task base (T1..T8), used to compile and update the wiki
set -euo pipefail
R=$X/wikirepo; rm -rf "$R"; mkdir -p "$R"; cd "$R"; git init -q -b main; git config user.name dev; git config user.email dev@example.com
for t in ${TASKS:-T1 T2 T3 T4 T5 T6 T7 T8}; do
  base=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['base'])" "$X/tasks/$t/meta.json")
  find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
  git -C "$UP" archive "$base" | tar x; python3 -I "$C/prep.py" .
  git add -A; git commit -q --allow-empty -m "State before $t"; git tag "base-$t"; echo "$t $(git rev-parse --short HEAD) $(git show --shortstat --format= HEAD)"
done
