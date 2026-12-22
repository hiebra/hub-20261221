#!/usr/bin/env python3
"""run.py — ask every question in each condition, several times, in parallel.

  run.py <questions.json> <exp-dir> <conditions e.g. A,B> <reps> [jobs]

<exp-dir> holds a/proj (project with .wiki/), b/proj (same commit, no .wiki/)
and c/empty (no code at all). Each turn is one fresh headless session written
to <exp-dir>/runs/<cond>-<id>-<rep>.jsonl. Finished turns are not repeated.
"""
import json, os, subprocess, sys, glob
from concurrent.futures import ThreadPoolExecutor

qfile, exp, conds, reps = sys.argv[1], sys.argv[2], sys.argv[3].split(','), int(sys.argv[4])
jobs = int(sys.argv[5]) if len(sys.argv) > 5 else 4
here = os.path.dirname(os.path.abspath(__file__))
plugin = glob.glob(os.path.expanduser('~/.claude/plugins/synced/*/wiki'))[0]
project_name = os.environ.get('PROJECT_NAME', 'el proyecto')
questions = json.load(open(qfile))
os.makedirs(f'{exp}/runs', exist_ok=True)

def prompt(cond, q):
    if cond == 'A':   # the wiki query command, local wiki
        return (f"/wiki:query {q['question']} --local\n"
                f"(Los ficheros de referencia del plugin están en {plugin}/skills/wiki-manager/references/)")
    if cond == 'B':   # the bare question, project without .wiki/
        return q['question']
    if cond == 'C':   # no code: what the model answers from memory
        return f"Sobre {project_name}: {q['question']}"
    raise SystemExit(cond)

cwd = {'A': f'{exp}/a/proj', 'B': f'{exp}/b/proj', 'C': f'{exp}/c/empty'}

def done(out):
    try:
        return any('"type":"result"' in l for l in open(out))
    except OSError:
        return False

def one(job):
    cond, q, rep = job
    out = f"{exp}/runs/{cond}-{q['id']}-{rep}.jsonl"
    if not done(out):
        subprocess.run([f'{here}/ask.sh', cwd[cond], out, 'Read,Glob,Grep', prompt(cond, q)])
    return out, done(out)

todo = [(c, q, r) for r in range(1, reps + 1) for q in questions for c in conds]
with ThreadPoolExecutor(jobs) as ex:
    for out, ok in ex.map(one, todo):
        print(('ok   ' if ok else 'FAIL ') + os.path.basename(out), flush=True)
