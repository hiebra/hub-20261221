"""make_tasks.py <upstream clone> <out dir>: one folder per real change with prompt.md, gold.patch, tests.patch, meta.json"""
import subprocess,sys,json,re,pathlib
R,O=sys.argv[1],pathlib.Path(sys.argv[2])
g=lambda *a:subprocess.run(['git','-C',R,*a],capture_output=True,text=True,check=True).stdout
T=[('T1','e99be9b37','modificacion'),('T2','6dae044af','correccion'),('T3','75f1ea690','modificacion'),('T4','2a39e06d9','correccion'),
   ('T5','34f667173','alta'),('T6','4a2aecb0d','alta'),('T7','e64a1127d','baja'),('T8','c325ead51','modificacion')]
for i,c,k in T:
    c=g('rev-parse',c).strip(); f=g('diff-tree','-r','--no-commit-id','--name-only',c).split('\n')
    p=next(x for x in f if x.endswith('proposal.md')); d=p.rsplit('/',1)[0]
    prop=re.split(r'^## (?:Capabilities|Impact|Non-goals)',g('show',f'{c}:{p}'),flags=re.M)[0]
    prop=re.sub(r'^# Proposal\s*','',prop)
    delta='\n\n'.join(g('show',f'{c}:{x}') for x in g('ls-tree','-r','--name-only',c,d+'/specs').split())
    o=O/i; o.mkdir(parents=True,exist_ok=True)
    (o/'prompt.md').write_text(f'{prop.strip()}\n\n## Requirements\n\n{delta.strip()}\n')
    tests=[x for x in f if '/src/test/' in x]; main=[x for x in f if '/src/main/' in x]
    (o/'gold.patch').write_text(g('diff','--binary',c+'^',c,'--',*main)); (o/'tests.patch').write_text(g('diff','--binary',c+'^',c,'--',*tests))
    json.dump(dict(id=i,commit=c,base=g('rev-parse',c+'^').strip(),kind=k,date=g('show','-s','--format=%cs',c).strip(),change=d.split('/')[-1],tests=tests,main=main),open(o/'meta.json','w'),indent=1)
    print(i,k,len(prop.split()),'+',len(delta.split()),'words',len(main),'main',[t.split('/')[-1] for t in tests], sorted(set(re.findall(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)+\b',prop+delta)))[:12])
