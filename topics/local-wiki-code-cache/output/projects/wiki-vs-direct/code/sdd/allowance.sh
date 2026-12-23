#!/usr/bin/env bash
# allowance.sh [max percent, default 95]: exits 0 only while every OpenCode Go usage window is below it.
# Past the limit, OpenCode keeps answering if the account has "Use balance" on, and charges the balance: warn and stop.
curl -sS -m 30 https://opencode.ai/zen/go/v1/usage -H 'Authorization: Bearer dummy' | python3 -I -c '
import json,sys
u=json.load(sys.stdin)["usage"]; m=int(sys.argv[1]); bad={k:v for k,v in u.items() if v["status"]!="ok" or v["percent"]>=m}
print(" ".join("%s=%s%%"%(k,v["percent"]) for k,v in u.items()),file=sys.stderr)
for k,v in bad.items(): print("AVISO: limite %s de OpenCode Go al %s%% (se restablece %s). Si \"Use balance\" esta activado, seguir COBRA EXTRA del saldo de la cuenta."%(k,v["percent"],v["resetsAt"]),file=sys.stderr)
sys.exit(75 if bad else 0)' "${1:-95}"
