#!/usr/bin/env bash
# build_wikis.sh <task>...: compiles the wiki at the base of the first task (or updates the previous one) and snapshots it per task
set -uo pipefail
G=$(realpath "$C/../../../git-delta-manifest/code/git-delta-manifest.sh" 2>/dev/null || true)
D="config/src/main credentials/src/main storage/src/main server/src/main aidial-core-plugin-api/src/main"
for t in "$@"; do
  run=$X/wikibuild/$t; mkdir -p "$run" "$X/wikis"; [ -d "$X/wikis/$t" ] && continue
  "$C/allowance.sh" || { echo "$t not started: OpenCode Go allowance"; exit 75; }
  prev=$X/wikibuild/tree
  if [ ! -d "$prev" ]; then git clone -q -b "base-$t" --single-branch "$X/wikirepo" "$prev"; git -C "$prev" remote remove origin; git -C "$prev" checkout -q -B main
    SRC_DIRS="$D" bash "$C/../setup-wiki.sh" "$prev" dial-core "AI DIAL Core" main > "$run/setup.log" 2>&1 || exit 1
  else git -C "$prev" fetch -q "$X/wikirepo" "refs/tags/base-$t" && git -C "$prev" reset -q --hard FETCH_HEAD
    ls -d "$prev"/aidial-core-plugin-api/src/main >/dev/null 2>&1 || DD=${D% *}
    (cd "$prev" && bash "$HUBT/incremental-repo-ingest/output/projects/git-delta-manifest/code/git-delta-manifest.sh" .wiki dial-core . main $D) > "$run/setup.log" 2>&1 || exit 1
  fi
  rm -f "$prev/.git/FETCH_HEAD"; rm -rf "$run/proj"; mkdir "$run/proj"; cp -a "$prev/." "$run/proj/"
  s=$(date +%s)
  WATCH=1 CONF=$X/conf/compile timeout 2700 "$C/sandbox.sh" "$run" opencode run --format json -m opencode-go/qwen3.8-flash --title compile --command wiki-compile -- "--local" < /dev/null > "$run/events.jsonl" 2> "$run/err.txt"
  echo "$t exit=$? $(( $(date +%s)-s ))s articles=$(ls "$run"/proj/.wiki/wiki/{concepts,topics,references}/*.md | grep -vc _index)"
  [ -e "$run/STOPPED_BY_LIMIT" ] && { cat "$run/STOPPED_BY_LIMIT"; echo "$t stopped: restore $prev/.wiki from the previous snapshot and repeat"; exit 75; }
  rm -rf "$prev/.wiki"; cp -a "$run/proj/.wiki" "$prev/.wiki"; cp -a "$run/proj/.wiki" "$X/wikis/$t"; rm -rf "$run"/{up,wk,proj}
done
