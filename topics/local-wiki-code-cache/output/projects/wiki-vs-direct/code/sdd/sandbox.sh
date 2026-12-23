#!/usr/bin/env bash
# sandbox.sh <run dir> <command...>: runs the command in its own mount, pid and network namespaces.
# Visible: <run dir>/proj as /work/proj, the toolchain, OpenCode and its config. Hidden: every other
# copy of the project, the specs, other runs, transcripts. Network: opencode.ai only, through relay.py, started here for this run.
# EXTRA: more directories to keep visible at their own path (qmd and its models).
# Needs: S (runtime root), CONF (OpenCode config home).
set -euo pipefail
run=$(realpath "$1"); shift
export run HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$run"/{up,wk,data,state,cache}
# the network filter lives as long as this run
SOCK=$run/relay.sock; rm -f "$SOCK"; export SOCK
python3 "$HERE/relay.py" out "$SOCK" >> "$run/relay.log" 2>&1 & relay=$!
trap 'kill $relay 2>/dev/null' EXIT; trap 'exit 143' TERM INT
for _ in $(seq 50); do [ -S "$SOCK" ] && break; sleep 0.1; done
# WATCH=1 (runs that use the model): stop the run, with a warning, as soon as a Go usage window is exhausted
if [ -n "${WATCH:-}" ]; then
  me=$$; ( while sleep "${WATCH_EVERY:-60}"; do rc=0; "$HERE/allowance.sh" 99 2> "$run/allowance.txt" || rc=$?; [ $rc = 75 ] || continue  # set -e is on
    cp "$run/allowance.txt" "$run/STOPPED_BY_LIMIT"; pkill -KILL -P "$me" unshare; break; done ) & watch=$!
  trap 'kill $relay $watch 2>/dev/null' EXIT
fi
unshare --kill-child -m -n -p -f --mount-proc bash -euo pipefail -c '
  python3 -c "import fcntl,socket,struct;s=socket.socket();fcntl.ioctl(s,0x8914,struct.pack(\"16sh\",b\"lo\",0x1|0x40))"
  st=$(mktemp -d /mnt/st.XXXX); mount -t tmpfs tmpfs "$st"; cd "$st"
  mkdir -p proj run gh oc tools conf; cp "$HERE/relay.py" relay.py
  mount --bind "$run/proj" proj; mount --bind "$run" run
  mount -t overlay overlay -o lowerdir="$S/gh",upperdir="$run/up",workdir="$run/wk" gh
  mount --bind "$S/oc" oc; mount --bind "$S/tools" tools; mount --bind "$CONF" conf; touch sock; mount --bind "$SOCK" sock
  for d in ${EXTRA:-}; do mkdir -p "x$d"; mount --bind "$d" "x$d"; done
  mount -t tmpfs tmpfs /home; mount -t tmpfs tmpfs /tmp; mkdir -p /root/.claude; mount -t tmpfs tmpfs /root/.claude
  mkdir -p /work/proj "$CONF" "$S"/{oc,tools,gh}
  for d in ${EXTRA:-}; do mkdir -p "$d"; mount --bind "x$d" "$d"; done
  mount --bind proj /work/proj; mount --bind conf "$CONF"; mount --bind oc "$S/oc"; mount --bind tools "$S/tools"; mount --bind gh "$S/gh"
  mkdir -p /tmp/x; mount --bind run /tmp/x
  python3 "$st/relay.py" in "$st/sock" 3999 & sleep 0.5
  export HTTPS_PROXY=http://127.0.0.1:3999 HTTP_PROXY=http://127.0.0.1:3999 NO_PROXY=localhost,127.0.0.1
  export https_proxy=$HTTPS_PROXY http_proxy=$HTTP_PROXY no_proxy=$NO_PROXY; unset JAVA_TOOL_OPTIONS
  export XDG_CONFIG_HOME="$CONF" XDG_DATA_HOME=/tmp/x/data XDG_STATE_HOME=/tmp/x/state XDG_CACHE_HOME=/tmp/x/cache
  export GRADLE_USER_HOME="$S/gh" PATH="$S/tools/bin:$S/oc/node_modules/.bin:$PATH" run=
  cd /work/proj; "$@"' _ "$@"
