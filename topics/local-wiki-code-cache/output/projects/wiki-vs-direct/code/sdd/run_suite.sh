#!/usr/bin/env bash
# run_suite.sh <reps> <parallel> <task>...: conditions interleaved, resumable (finished runs are skipped)
reps=$1 par=$2; shift 2
for r in $(seq 1 "$reps"); do for t in "$@"; do for c in plain wiki qmd; do echo "$t $c $r"; done; done; done |
  xargs -P "$par" -L1 bash -c '"$C/run_task.sh" $0 $1 $2 || exit 255; d=$X/runs/$0-$1-$2; [ -e "$d/judge/tests.json" ] || "$C/judge.sh" $0 "$d/judge" "$d/result.patch"'
