#!/usr/bin/env python3
"""summarize.py — one row per turn: cost, tokens, tool calls, what was read.

  summarize.py <exp-dir> > runs.csv     (answers go to <exp-dir>/answers.json)
"""
import json, sys, glob, os, csv, re
exp = sys.argv[1]

def opencode_result(f):
    """An OpenCode event stream reduced to the fields of a Claude Code result."""
    ev = [json.loads(l) for l in open(f) if l.startswith('{')]
    fin = [e['part'] for e in ev if e['type'] == 'step_finish']
    if not fin or fin[-1].get('reason') != 'stop': return None, []
    tools = [e['part'] for e in ev if e['type'] == 'tool_use']
    tok = lambda *k: sum(p['tokens'][k[0]] if len(k) == 1 else p['tokens'][k[0]][k[1]] for p in fin)
    last = max(i for i, e in enumerate(ev) if e['type'] == 'step_start')
    text = '\n'.join(e['part']['text'] for e in ev[last:] if e['type'] == 'text')
    return dict(result=text, total_cost_usd=sum(p['cost'] for p in fin), num_turns=len(fin), is_error=False,
                duration_ms=ev[-1]['timestamp'] - ev[0]['timestamp'],
                usage=dict(input_tokens=tok('input'), cache_creation_input_tokens=tok('cache', 'write'),
                           cache_read_input_tokens=tok('cache', 'read'), output_tokens=tok('output') + tok('reasoning'))), tools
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
    if not res:
        res, parts = opencode_result(f)
        for p in parts:
            tools.append(p['tool']); arg = json.dumps(p['state'].get('input', {}))
            if '.wiki' in arg: wiki_reads += 1
            elif re.search(r'src/|\.java', arg): src_reads += 1
    if not res: continue
    u = res.get('usage', {})
    tokens_in = u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)
    rows.append(dict(cond=cond, q=qid, rep=rep, cost_usd=round(res.get('total_cost_usd', 0), 6),
                     tokens_in=tokens_in, tokens_out=u.get('output_tokens', 0), turns=res.get('num_turns'),
                     seconds=round(res.get('duration_ms', 0) / 1000, 1), tool_calls=len(tools),
                     calls_touching_wiki=wiki_reads, calls_touching_src=src_reads,
                     is_error=res.get('is_error')))
    answers[name] = res.get('result', '')
w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
json.dump(answers, open(f'{exp}/answers.json', 'w'), ensure_ascii=False, indent=1)
