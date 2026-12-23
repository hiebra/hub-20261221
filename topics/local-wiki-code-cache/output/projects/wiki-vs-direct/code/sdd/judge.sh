#!/usr/bin/env bash
# judge.sh <task> <out dir> <patch or -> : applies the patch to the base, overlays the change's own tests and runs those classes
set -uo pipefail
t=$1 run=$2 patch=$3; H=$(cd "$(dirname "$0")" && pwd); M=$X/tasks/$t/meta.json
q() { python3 -I -c "import json,sys;m=json.load(open(sys.argv[1]));print($1)" "$M"; }
rm -rf "$run"; mkdir -p "$run/proj"; run=$(realpath "$run")
git -C "$UP" archive "$(q "m['base']")" | tar x -C "$run/proj"; python3 -I "$H/prep.py" "$run/proj"; cd "$run/proj"; git init -q
printf 'build/\n.gradle/\n.wiki/\n' >> .gitignore
[ "$patch" = - ] || git apply --whitespace=nowarn --exclude='*/src/test/*' "$patch" || { echo '{"error":"patch"}' > "$run/verdict.json"; exit 1; }
for f in $(q "' '.join(m['judge_files'])"); do mkdir -p "$(dirname "$f")"; git -C "$UP" show "$(q "m['commit']"):$f" > "$f"; done
# a unit test of the base that the change itself edits, but which is not used as a judge, must not break compilation
for f in $(q "' '.join(x for x in m['tests'] if x.endswith('.java') and x not in m['judge_files'])"); do rm -f "$f"; done
CONF=$X/conf/plain timeout 900 "$H/sandbox.sh" "$run" gradle --continue :server:test $(q "' '.join('--tests *.'+c for c in m['judge_classes'])") > "$run/gradle.log" 2>&1
python3 -I - "$run" <<'P'
import sys,glob,json,xml.etree.ElementTree as E
r=sys.argv[1]; o={}
for f in glob.glob(r+'/proj/server/build/test-results/test/*.xml'):
    for c in E.parse(f).getroot().iter('testcase'):
        o[c.get('classname').split('.')[-1]+'.'+c.get('name')]='fail' if (c.find('failure') is not None or c.find('error') is not None) else 'skip' if c.find('skipped') is not None else 'pass'
json.dump(o,open(r+'/tests.json','w'),indent=0,sort_keys=True); print(r.split('/')[-1],len(o),'tests',sum(v=='fail' for v in o.values()),'fail')
P
rm -rf "$run"/{up,wk,proj/*/build,proj/.gradle}
