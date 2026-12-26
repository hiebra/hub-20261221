"""judge_names.py <out dir of check_cases.py> <cases.tsv>: one row per case, from its result.json.

Names the judge needs that did not exist before the change, and whether the spec gives them. A needed name is one
that javac reports as missing in the old version, or one in the tests that the solution adds and that appears
nowhere in the old Java code. The spec is proposal, design and specs at the spec commit; tasks are looked at apart.
Needs CLONE, as check_cases.py."""
import csv,json,os,re,subprocess,sys
CLONE=os.environ['CLONE']
def git(*a): return subprocess.run(['git','-C',CLONE,*a],capture_output=True,text=True).stdout
ID=re.compile(r'[A-Za-z_]\w{3,}')
def strip(s): return re.sub(r'"""(?:.|\n)*?"""|"(?:\\.|[^"\\\n])*"|/\*(?:.|\n)*?\*/|//.*','',s)
def word(w,t): return re.search(r'\b'+re.escape(w)+r'\b',t) is not None
def prop(w): # accessor -> property
    m=re.match(r'(?:get|is|set)([A-Z]\w*)$',w); return m[1][0].lower()+m[1][1:] if m else None
print('change','before_ok','before_fail','after_ok','after_fail','not_compiling','other_javac','in_spec','only_in_tasks','not_in_spec',sep='\t')
for r in csv.DictReader(open(sys.argv[2]),delimiter='\t'):
    f=f"{sys.argv[1]}/{r['change']}/result.json"
    if not os.path.exists(f): continue
    d=json.load(open(f)); n=d['change']; need=set(); other=0; notc=[]
    for m,b in d['before'].items():
        if b['compile_errors']: notc.append(m)
        for e in b['compile_errors']:
            s=re.search(r'symbol:\s+(?:static )?(?:class|method|variable|interface) (\w+)',e)
            if s: need.add(s[1])
            elif not re.search(r'static import|package .* does not exist',e): other+=1
    tests='\n'.join(strip(git('show',d['last']+':'+p)) for p in d['tests'])
    added=strip('\n'.join(l[1:] for l in git('diff','--no-renames',d['base'],d['last'],'--',*d['main']).splitlines() if l.startswith('+') and not l.startswith('+++')))
    cand=set(ID.findall(tests))&set(ID.findall(added))-need
    if cand:
        old=subprocess.run(['git','-C',CLONE,'grep','-hoIwF',*sum((['-e',c] for c in cand),[]),d['base'],'--','*.java'],capture_output=True,text=True).stdout
        need|=cand-set(old.split())
    files=git('ls-tree','-r','--name-only',r['commit_spec'],'openspec/changes/'+n+'/').split()
    spec='\n'.join(git('show',r['commit_spec']+':'+p) for p in files if not p.endswith('tasks.md')); tasks='\n'.join(git('show',r['commit_spec']+':'+p) for p in files if p.endswith('tasks.md'))
    named=lambda w,t: word(w,t) or bool(prop(w)) and word(prop(w),t)
    a=[w for w in need if named(w,spec)]; k=[w for w in need if w not in a and named(w,tasks)]; z=need-set(a)-set(k)
    c=lambda ts,s: sum(v[0]==s for v in ts.values()); bt={k:v for b in d['before'].values() for k,v in b['tests'].items()}
    print(n,c(bt,'ok'),c(bt,'fail'),c(d['after']['tests'],'ok'),c(d['after']['tests'],'fail'),','.join(notc) or '-',other,*(','.join(sorted(x)) or '-' for x in (a,k,z)),sep='\t')
