#!/usr/bin/env python3
"""report.py — tables for one run: verdicts and cost per condition and per question type.

  report.py <questions.json> <dir with runs.csv and grades.json>
"""
import csv, json, sys, statistics as st, collections
qfile, d = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(f'{d}/runs.csv'))); gr = json.load(open(f'{d}/grades.json'))
typ = {q['id']: q['type'] for q in json.load(open(qfile))}
for r in rows:
    r['v'] = gr[f"{r['cond']}-{r['q']}-{r['rep']}"]['veredicto']; r['type'] = typ[r['q']]
num = lambda rs, k: [float(r[k]) for r in rs]
print('cond turns verdicts | cost mean(median) total | tokens_in mean | tools | seconds | zero-tool turns | turns touching src | touching .wiki')
for c in 'ABC':
    rs = [r for r in rows if r['cond'] == c]
    if not rs: continue
    print(c, len(rs), dict(collections.Counter(r['v'] for r in rs)),
          '| %.2f (%.2f) %.2f' % (st.mean(num(rs, 'cost_usd')), st.median(num(rs, 'cost_usd')), sum(num(rs, 'cost_usd'))),
          '| %.0f' % st.mean(num(rs, 'tokens_in')), '| %.1f' % st.mean(num(rs, 'tool_calls')), '| %.1f' % st.mean(num(rs, 'seconds')),
          '|', sum(int(r['tool_calls']) == 0 for r in rs), '|', sum(int(r['calls_touching_src']) > 0 for r in rs),
          '|', sum(int(r['calls_touching_wiki']) > 0 for r in rs))
print('\ntype: A correct/turns cost tokens tools sec | B ...')
for t in dict.fromkeys(typ.values()):
    line = t
    for c in 'AB':
        rs = [r for r in rows if r['cond'] == c and r['type'] == t]
        line += ' | %s %d/%d %.2f %.0f %.1f %.1f' % (c, sum(r['v'] == 'correcta' for r in rs), len(rs), st.mean(num(rs, 'cost_usd')),
                                                     st.mean(num(rs, 'tokens_in')), st.mean(num(rs, 'tool_calls')), st.mean(num(rs, 'seconds')))
    print(line)
print('\nquestion: A correct cost src-turns | B correct cost zero-tool | C verdict | A-B cost')
cheaper = 0
for q in typ:
    a = [r for r in rows if r['cond'] == 'A' and r['q'] == q]; b = [r for r in rows if r['cond'] == 'B' and r['q'] == q]
    c = [r for r in rows if r['cond'] == 'C' and r['q'] == q]
    da = st.mean(num(a, 'cost_usd')) - st.mean(num(b, 'cost_usd')); cheaper += da < 0
    print(q, '| A %d/%d %.2f %d' % (sum(r['v'] == 'correcta' for r in a), len(a), st.mean(num(a, 'cost_usd')), sum(int(r['calls_touching_src']) > 0 for r in a)),
          '| B %d/%d %.2f %d' % (sum(r['v'] == 'correcta' for r in b), len(b), st.mean(num(b, 'cost_usd')), sum(int(r['tool_calls']) == 0 for r in b)),
          '| C', ','.join(r['v'] for r in c), '| %+.2f' % da)
print('A cheaper than B in', cheaper, 'of', len(typ), 'questions')
print('not correct:', sorted((r['cond'], r['q'], r['rep'], r['v'], gr[f"{r['cond']}-{r['q']}-{r['rep']}"]['motivo']) for r in rows if r['v'] != 'correcta' and r['cond'] != 'C'))
