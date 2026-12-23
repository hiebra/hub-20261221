#!/usr/bin/env bash
# run_task.sh <task> <wiki|qmd|plain> <rep>: one isolated implementation run. Needs S, X (experiment dir), UP (upstream clone), SOCK.
set -uo pipefail
t=$1 c=$2 r=$3; H=$(cd "$(dirname "$0")" && pwd); run=$X/runs/$t-$c-$r
[ -e "$run/done" ] && exit 0
"$H/allowance.sh" || { echo "$t $c $r not started: OpenCode Go allowance"; exit 75; }
rm -rf "$run"; mkdir -p "$run/proj"
base=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['base'])" "$X/tasks/$t/meta.json")
git -C "$UP" archive "$base" | tar x -C "$run/proj"; python3 -I "$H/prep.py" "$run/proj"
[ "$c" = plain ] || cp -r "$X/wikis/$t" "$run/proj/.wiki"
if [ "$c" = qmd ]; then mkdir -p "$run/qmd"; cp "$X/qmdidx/$t.sqlite" "$run/qmd/index.sqlite"; cp -r "$X/qmdidx/$t.conf" "$run/qmd/conf"; export EXTRA="$S/qmd $S/qmdcache"; fi
cd "$run/proj"; printf 'build/\n.gradle/\n.wiki/\n' >> .gitignore
git init -q -b main; git add -A; git -c user.name=dev -c user.email=dev@example.com commit -qm "Initial import"
{ echo "Implement this change in the project."; echo; cat "$X/tasks/$t/prompt.md"; } > "$run/prompt.txt"
s=$(date +%s)
WATCH=1 CONF=$X/conf/$c timeout -k 10 "${TASK_TIMEOUT:-2400}" "$H/sandbox.sh" "$run" bash -c 'opencode run --format json -m opencode-go/qwen3.8-flash --title task -- "$(cat /tmp/x/prompt.txt)" < /dev/null' > "$run/events.jsonl" 2> "$run/err.txt"
echo "{\"exit\": $?, \"seconds\": $(( $(date +%s)-s ))}" > "$run/turn.json"
[ -e "$run/STOPPED_BY_LIMIT" ] && { cat "$run/STOPPED_BY_LIMIT"; echo "$t $c $r stopped: it will be repeated"; exit 75; }
git add -A; git diff --cached --binary > "$run/result.patch"
rm -rf "$run"/{up,wk}; touch "$run/done"
