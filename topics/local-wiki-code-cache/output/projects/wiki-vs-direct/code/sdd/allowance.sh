#!/usr/bin/env bash
# allowance.sh: exits 0 only while every OpenCode Go usage window is below 95 %; past the limit, usage may be paid from the account balance
curl -sS -m 30 https://opencode.ai/zen/go/v1/usage -H 'Authorization: Bearer dummy' | python3 -I -c '
import json,sys
u=json.load(sys.stdin)["usage"]; print({k:(v["status"],v["percent"],v["resetsAt"]) for k,v in u.items()},file=sys.stderr)
sys.exit(any(v["status"]!="ok" or v["percent"]>=95 for v in u.values()))'
