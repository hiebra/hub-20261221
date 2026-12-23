#!/usr/bin/env bash
# index_qmd.sh <task>...: qmd index (full text and embeddings) of each wiki snapshot, with the path it has inside the sandbox
set -euo pipefail
for t in "$@"; do run=$X/qmdbuild/$t; rm -rf "$run"; mkdir -p "$run/proj" "$run/qmd/conf" "$X/qmdidx"; cp -r "$X/wikis/$t" "$run/proj/.wiki"
  EXTRA="$S/qmd $S/qmdcache" CONF=$X/conf/qmd "$C/sandbox.sh" "$run" bash -c 'qmd collection add .wiki/wiki --name wiki && qmd embed' > "$run/log" 2>&1
  cp "$run/qmd/index.sqlite" "$X/qmdidx/$t.sqlite"; rm -rf "$X/qmdidx/$t.conf"; cp -r "$run/qmd/conf" "$X/qmdidx/$t.conf"; tail -1 "$run/log"; done
