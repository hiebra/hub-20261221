#!/usr/bin/env bash
# ask.sh — one headless Claude Code turn in a directory; saves the full event stream.
#   ask.sh <dir> <out.jsonl> <allowed-tools> <prompt>
# The model is pinned; MCP servers are off so both conditions see the same tools.
set -uo pipefail
dir=$1 out=$2 tools=$3 prompt=$4
model=${MODEL:-claude-fable-5-2}
cd "$dir" || exit 2
claude -p "$prompt" --model "$model" --output-format stream-json --verbose \
  --strict-mcp-config --allowedTools "$tools" > "$out" 2> "$out.err" < /dev/null
echo "exit=$? $(date -u +%FT%TZ)" >> "$out.err"
