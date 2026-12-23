#!/usr/bin/env bash
# ask-opencode.sh — one headless OpenCode turn in a directory; saves the event stream.
#   ask-opencode.sh <dir> <out.jsonl> <read|write> <command or -> <prompt>
# The caller exports an isolated XDG_CONFIG_HOME whose opencode.json only allows
# read/glob/grep/list; "write" adds what /wiki-compile needs (edit, subagents and
# a few shell commands). <command> is an installed command such as wiki-query.
set -uo pipefail
dir=$1 out=$2 mode=$3 cmd=$4 prompt=$5
model=${MODEL:-opencode-go/qwen3.8-flash}
skill=$XDG_CONFIG_HOME/opencode
if [ "$mode" = write ]; then
  export OPENCODE_PERMISSION="{\"*\":\"deny\",\"read\":\"allow\",\"glob\":\"allow\",\"grep\":\"allow\",\"list\":\"allow\",\"edit\":\"allow\",\"task\":\"allow\",\"todowrite\":\"allow\",\"external_directory\":{\"*\":\"deny\",\"$skill/**\":\"allow\"},\"bash\":{\"*\":\"deny\",\"ls*\":\"allow\",\"wc*\":\"allow\",\"date*\":\"allow\",\"mkdir*\":\"allow\",\"mv .wiki/*\":\"allow\",\"grep*\":\"allow\",\"cat*\":\"allow\",\"head*\":\"allow\",\"git show*\":\"allow\",\"git diff*\":\"allow\",\"git log*\":\"allow\"}}"
fi
args=(run --format json -m "$model" --title "$(basename "$out" .jsonl)")
[ "$cmd" = - ] || args+=(--command "$cmd")
cd "$dir" || exit 2
timeout "${TURN_TIMEOUT:-900}" opencode "${args[@]}" -- "$prompt" > "$out" 2> "$out.err" < /dev/null
echo "exit=$? $(date -u +%FT%TZ)" >> "$out.err"
