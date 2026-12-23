"""collect.py <experiment dir> [out.csv]: one row per run. F2P: tests that fail on the base and pass with the original change; P2P: pass on both."""
import sqlite3,json,sys,glob,os,csv,collections,statistics as st
X=sys.argv[1]; T=lambda p:json.load(open(p)) if os.path.exists(p) else {}
rows=[]
for d in sorted(glob.glob(X+'/runs/*')):
    if not os.path.exists(d+'/judge/tests.json'): continue
    t,c,r=os.path.basename(d).split('-'); m=T(f'{X}/tasks/{t}/meta.json')
    b,g,o=T(f'{X}/validate/{t}-base/tests.json'),T(f'{X}/validate/{t}-gold/tests.json'),T(d+'/judge/tests.json')
    f2p=[k for k,v in g.items() if v=='pass' and b.get(k)!='pass']; p2p=[k for k,v in g.items() if v=='pass' and b.get(k)=='pass']
    # OpenCode's database, not the event stream: the stream leaves out what subagents do and cost
    db=sqlite3.connect(glob.glob(d+'/data/opencode/*.db')[0]); n=cost=ti=to=0; tools=collections.Counter(); wiki=q=0
    subs=db.execute('select count(*) from session where parent_id is not null').fetchone()[0]
    for (x,) in db.execute('select data from message'):
        x=json.loads(x)
        if x.get('role')=='assistant' and x.get('tokens'): k=x['tokens']; n+=1; cost+=x.get('cost') or 0; ti+=k['input']+k['cache']['read']+k['cache']['write']; to+=k['output']+k.get('reasoning',0)
    for (x,) in db.execute('select data from part'):
        x=json.loads(x)
        if x.get('type')=='tool':
            i=json.dumps(x['state'].get('input',{})); tools[x['tool']]+=1; wiki+='.wiki' in i or 'qmd ' in i or (x['tool']=='skill' and 'wiki' in i); q+='qmd ' in i
    turn=T(d+'/turn.json')
    pf=sum(o.get(k)=='pass' for k in f2p); pp=sum(o.get(k)=='pass' for k in p2p)
    rows.append(dict(task=t,kind=m['kind'],cond=c,rep=r,resolved=int(pf==len(f2p) and pp==len(p2p) and bool(f2p)),f2p=f'{pf}/{len(f2p)}',p2p=f'{pp}/{len(p2p)}',compiled=int(bool(o)),exit=turn.get('exit'),seconds=turn.get('seconds'),steps=n,subagents=subs,tools=sum(tools.values()),wiki_calls=wiki,qmd_calls=q,cost=round(cost,5),tokens_in=ti,tokens_out=to))
for r in rows: print(*r.values(),sep='\t')
for c in ('plain','wiki','qmd'):
    s=[r for r in rows if r['cond']==c]
    if s: print(c,len(s),'resolved',sum(r['resolved'] for r in s),*(f'{k} mean {st.mean(r[k] for r in s):.4g} median {st.median(r[k] for r in s):.4g}' for k in ('cost','seconds','tokens_in','steps')),sep=' | ')
if len(sys.argv)>2 and rows:
    w=csv.DictWriter(open(sys.argv[2],'w'),rows[0].keys()); w.writeheader(); w.writerows(rows)
