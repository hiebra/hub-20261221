#!/usr/bin/env python3
"""summarize.py — one row per turn: cost, tokens, tool calls, what was read.

  summarize.py <exp-dir> > runs.csv     (answers go to <exp-dir>/answers.json)
"""
import json, sys, glob, os, csv, re
exp = sys.argv[1]
rows, answers = [], {}
for f in sorted(glob.glob(f'{exp}/runs/[ABC]-*.jsonl')):
    name = os.path.basename(f)[:-6]
    cond, qid, rep = name.split('-')
    tools, wiki_reads, src_reads, res = [], 0, 0, None
    for line in open(f):
        try: e = json.loads(line)
        except ValueError: continue
        if e.get('type') == 'assistant':
            for b in e['message'].get('content', []):
                if b.get('type') == 'tool_use':
                    tools.append(b['name'])
                    arg = json.dumps(b.get('input', {}))
                    if '.wiki' in arg: wiki_reads += 1
                    if re.search(r'src/|\.java', arg): src_reads += 1
        elif e.get('type') == 'result':
            res = e
    if not res: continue
    u = res.get('usage', {})
    tokens_in = u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)
    rows.append(dict(cond=cond, q=qid, rep=rep, cost_usd=round(res.get('total_cost_usd', 0), 4),
                     tokens_in=tokens_in, tokens_out=u.get('output_tokens', 0), turns=res.get('num_turns'),
                     seconds=round(res.get('duration_ms', 0) / 1000, 1), tool_calls=len(tools),
                     calls_touching_wiki=wiki_reads, calls_touching_src=src_reads,
                     is_error=res.get('is_error')))
    answers[name] = res.get('result', '')
w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
json.dump(answers, open(f'{exp}/answers.json', 'w'), ensure_ascii=False, indent=1)
