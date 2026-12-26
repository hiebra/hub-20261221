"""check_cases.py <cases.tsv> <out dir> [change ...]: does each case's judge tell done from not done?

For every case it runs the change's tests, new or modified,
  after:   on the last code commit, once with network (fills the Maven repository) and once without;
  before:  on the parent of the first code commit with those tests copied in, without network, one module at a
           time so that a module that does not compile does not hide the others.
"Without network" is a network namespace of its own, with every interface down, plus mvn -o.

An optional column `base` replaces that parent, for changes with other people's commits in between.

Needs root (unshare), and in the environment: CLONE, a clone with full history; WT, the worktree to use (its
contents are wiped); MVN, a Maven >= 3.9.12; MAVEN_ARGS for settings and local repository.
Writes <out>/<change>/{after-net,after,before-<module>}.log and <out>/<change>/result.json."""
import csv,glob,json,os,re,subprocess,sys,time
import xml.etree.ElementTree as ET
CLONE,WT,MVN=os.environ['CLONE'],os.environ['WT'],os.environ['MVN']
CODE=re.compile(r'\.(java|kt|groovy)$')
def git(*a,d=CLONE): return subprocess.run(['git','-C',d,*a],capture_output=True,text=True,check=True).stdout
def checkout(c):
    if not os.path.isdir(WT): git('worktree','add','--detach',WT,c)
    git('checkout','-qf','--detach',c,d=WT); git('clean','-qfdx',d=WT)
def reports():
    r={}
    for f in glob.glob(WT+'/**/target/surefire-reports/TEST-*.xml',recursive=True):
        for t in ET.parse(f).getroot().iter('testcase'):
            bad=t.find('failure') if t.find('failure') is not None else t.find('error')
            s='skip' if t.find('skipped') is not None else 'ok' if bad is None else 'fail'
            k=t.get('classname').split('.')[-1]+'#'+t.get('name')
            r[k]=[s,'' if bad is None else (bad.get('type','')+': '+(bad.get('message') or ''))[:300]]
    return r
def mvn(mods,tests,log,net):
    for f in glob.glob(WT+'/**/target/surefire-reports',recursive=True): subprocess.run(['rm','-rf',f])
    c=[MVN,'-B','-ntp','-fae']+([] if net else ['-o'])+['-pl',','.join(mods),'-am','test','-Dtest='+','.join(x for t in tests for x in (t,t+'$*')),   # $*: test classes nested in them
       '-Dsurefire.failIfNoSpecifiedTests=false']
    if not net: c=['unshare','-n']+c
    t=time.time()
    with open(log,'w') as f:
        try: rc=subprocess.run(c,cwd=WT,stdout=f,stderr=subprocess.STDOUT,timeout=1500).returncode
        except subprocess.TimeoutExpired: rc='timeout'
    L=open(log,errors='replace').read()
    failed=sorted(set(re.findall(r'Failed to execute goal (\S+) .*? on project (\S+?):',L)))
    errs=sorted(set(re.findall(r'^\[ERROR\] (/\S+\.java:\[\d+,\d+\].*(?:\n(?:\[ERROR\] )?  (?:symbol|location|required|found).*)*)',L,re.M)))
    return dict(rc=rc,secs=round(time.time()-t),failed_goals=failed,compile_errors=[e.replace(WT+'/','') for e in errs],tests=reports())
def main():
    out=sys.argv[2]; only=sys.argv[3:]
    for r in csv.DictReader(open(sys.argv[1]),delimiter='\t'):
        n=r['change']; o=os.path.join(out,n)
        if only and n not in only or not only and os.path.exists(o+'/result.json'): continue
        os.makedirs(o,exist_ok=True); last=r['commit_codigo']
        first=next(c for c in git('rev-list','--first-parent','--reverse',r['commit_spec']+'..'+last).split()
                   if any(CODE.search(p) and not p.startswith('openspec/') for p in git('diff','--name-only',c+'^1',c).split('\n')))
        base=git('rev-parse',r.get('base') or first+'^1').strip()
        ch=[l.split('\t') for l in git('diff','--no-renames','--name-status',base,last).splitlines()]
        tf=[(s,p) for s,p in ch if '/src/test/' in p]
        # a changed Java file with no @Test is support code for the other tests
        istest=lambda s,p: s!='D' and p.endswith('.java') and '@Test' in git('show',last+':'+p) or s!='D' and p.endswith('.java') and '@ParameterizedTest' in git('show',last+':'+p)
        T=[p for s,p in tf if istest(s,p)]; sup=[(s,p) for s,p in tf if p not in T]
        mods=sorted({p.split('/src/test/')[0] for p in T}); cls=lambda ps:[os.path.basename(p)[:-5] for p in ps]
        res=dict(change=n,base=base[:12],last=last,modules=mods,tests=T,support=sup,main=[p for s,p in ch if '/src/main/' in p])
        checkout(last)
        res['after_net']=mvn(mods,cls(T),o+'/after-net.log',True); git('clean','-qfdx',d=WT)
        res['after']=mvn(mods,cls(T),o+'/after.log',False)
        res['before']={}
        for m in mods:
            checkout(base); mine=[p for p in T if p.startswith(m+'/src/test/')]
            for s,p in sup+[('M',p) for p in mine]:
                if s=='D': subprocess.run(['rm','-f',WT+'/'+p])
                else: git('checkout',last,'--',p,d=WT)
            res['before'][m]=mvn([m],cls(mine),o+'/before-'+m.replace('/','_')+'.log',False)
        json.dump(res,open(o+'/result.json','w'),indent=1)
        cnt=lambda t:{k:sum(v[0]==k for v in t.values()) for k in ('ok','fail','skip')}
        print(n,'after',res['after']['rc'],cnt(res['after']['tests']),*(f"| {m} rc={b['rc']} {cnt(b['tests'])} javac={len(b['compile_errors'])} {b['secs']}s" for m,b in res['before'].items()),flush=True)
main()
