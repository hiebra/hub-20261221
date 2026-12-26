"""rule.py <owner/repo> [v]: changes that follow the user's rule on the default branch (first parent):
spec lands on its own -> code lands -> archived on its own, and proposal/specs/design never change in between.
Clones without blobs into $CLONES (default ./clones); only trees are needed.
With a second argument it lists the changes: name, spec commit, last code commit, archive commit, code commits,
code files, JVM main files, JVM test files, other changes open at the same time."""
import subprocess,re,sys,collections,os,shutil
r=sys.argv[1]; D=os.environ.get('CLONES','clones'); d=os.path.join(D,r.replace('/','_'))
def g(*a): return subprocess.run(['git','-C',d,*a],capture_output=True,text=True,timeout=100).stdout
CODE=re.compile(r'\.(java|kt|scala|groovy|ts|tsx|js|jsx|py|go|rs|cs|php|rb|swift|vue|svelte|ex|dart)$'); JV=('.java','.kt','.scala','.groovy')
try:
    if not os.path.isdir(d):
        os.makedirs(D,exist_ok=True)
        if subprocess.run(['git','clone','-q','--bare','--single-branch','--filter=blob:none','https://github.com/'+r,d],timeout=150,capture_output=True).returncode: print(r,'CLONE',sep='\t'); sys.exit()
    raw=g('log','--first-parent','-m','--reverse','--no-renames','--raw','--abbrev=12','--format=@%h\t%cs\t%s'); S=[]
    for l in raw.splitlines():
        if l.startswith('@'): S.append([l[1:].split('\t',2),collections.defaultdict(dict),collections.defaultdict(dict),[]])
        elif l.startswith(':'):
            m=l.split('\t'); p=m[-1]; new,st=m[0].split()[3:5]
            a=re.match(r'(?:.*/)?openspec/changes/(archive/(?:\d{4}-\d\d-\d\d-)?)?(?!archive/)([^/]+)/((?:proposal|design|specs|tasks).*)$',p)
            if a:
                if st!='D': S[-1][2 if a[1] else 1][a[2]][a[3]]=new
            elif CODE.search(p) and not re.match(r'(openspec|\.[a-z]+)/',p): S[-1][3].append(p)
    P,R={}, {}
    for i,s in enumerate(S):
        for k in s[1]: P.setdefault(k,i)
        for k in s[2]: R.setdefault(k,i)
    sp=lambda f:{a:b for a,b in f.items() if not a.startswith('tasks')}
    ok=[]; marks=0
    for k,i in P.items():
        j=R.get(k)
        if j is None or j<=i or S[i][3] or S[j][3]: continue
        cur={}; upd=False; cs=[]
        for x in range(i,j+1):
            f=S[x][1].get(k,{}) if x<j else S[x][2][k]; new={**cur,**sp(f)}
            if x>i and new!=cur:
                if cs or S[x][3]: upd=True      # a spec edit once code has started landing
            cur=new
            if S[x][3]: cs.append(x)
        if not cs: continue
        marks+=1
        if not upd: ok.append((k,S[i][0][0],S[cs[0]][0][0],S[cs[-1]][0][0],S[j][0][0],cs))
    own=[]
    for k,p,a,b,z,cs in ok:
        i,j=P[k],R[k]; ov=sum(1 for o in P if o!=k and P[o]<j and R.get(o,10**9)>i)
        fs=[f for x in cs for f in S[x][3]]; jm=sum(f.endswith(JV) and '/test/' not in f for f in fs); jt=sum(f.endswith(JV) and '/test/' in f for f in fs)
        own.append((k,p,b,z,len(cs),len(set(fs)),jm,jt,ov))
    T=g('ls-tree','-r','--name-only','HEAD').split('\n'); jv=sum(x.endswith(JV) for x in T)
    print(r,'jvm=%d'%jv,'changes=%d'%len(set(P)|set(R)),'marcas=%d'%marks,'validos=%d'%len(own),'con_jvm=%d'%sum(o[6]>0 for o in own),'jvm+test=%d'%sum(o[6]>0 and o[7]>0 for o in own),'solos=%d'%sum(o[8]==0 for o in own),'jvm+test+solo=%d'%sum(o[6]>0 and o[7]>0 and o[8]==0 for o in own),sep='\t')
    if len(sys.argv)>2:
        for o in own: print('   ',*o)
except subprocess.TimeoutExpired: shutil.rmtree(d,ignore_errors=True); print(r,'TIMEOUT',sep='\t')
