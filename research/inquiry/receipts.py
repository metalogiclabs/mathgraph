"""Emit each local Bellman equation, without evaluating it in Python.
Also test exclusion and re-admission of an observational twin."""
import json,subprocess,sys,copy
from pathlib import Path
read=lambda f:[json.loads(x) for x in Path(f).read_text().splitlines()]
games,answers=read('graphs'),read('votes')
keys=json.load(open('key.json'))[1]
with open('Rows.lean','w') as out:
    print("""import Std
set_option maxRecDepth 10000
set_option maxHeartbeats 8000000
-- 0 is infinity, n+1 represents n
def takeBest (a b : Nat) := if a == 0 then b else if b == 0 then a else min a b
def query (c : Nat) (xs : List Nat) : Nat :=
  if xs.contains 0 then 0 else c + xs.foldl max 0
def row (goal : Bool) (qs : List Nat) (v : Nat) : Bool :=
  (if goal then 1 else qs.foldl takeBest 0) == v
""",file=out)
    rows=[]
    for g,a in zip(games,answers,strict=True):
        v=lambda t:0 if a[t] is None else a[t][0]+1
        for j,(ok,qs) in enumerate(g):
            terms=','.join(f'query {c} {[v(t) for t in ts]}' for c,ts in qs)
            rows.append('row '+('true' if ok else 'false')+' ['+terms+'] '+str(v(j)))
    for start in range(0,len(rows),30):
        print('example : ['+',\n'.join(rows[start:start+30])+'].all id = true := by decide +kernel',file=out)
    print(f'#eval "RESULT checked {len(rows)} rows"',file=out)

# A new world follows world 0 everywhere but needs a disjoint action.
# Every state with world 0 now loses its stop. No transitions change.
twin=[];counts={}
for k,g,a in zip(keys,games,answers,strict=True):
    if k['i']>=24:continue
    d=k['domain']
    count=counts.setdefault(d,[0,0])
    if a[0] is not None:
        count[0]+=1
        j=0
        while a[j][0]:
            j=next(t for t in g[j][1][a[j][1]][1] if 0 in k['states'][t][0])
        assert a[j][2] in k['act'][0]
        if d=='math':
            # Add a multiple of the degree-seven vanishing polynomial.
            u,b,c=k['data'][0]
            import math
            f=lambda x:u*x*x+b*x+c
            sign=lambda x:(x>0)-(x<0)
            alt=lambda x:f(x)+(1 if f(4)<=0 else -1)*math.prod(x-z for z in range(-3,4))
            assert all(alt(x)==f(x) for x in range(-3,4)) and sign(alt(4))!=sign(f(4))
        elif d=='software':
            # A regex matching exactly the positive samples with last target flipped.
            words=k['data'][1]
            bits=k['obs'][0]+[k['act'][0][0]//2,1-k['act'][0][0]%2]
            pat='^('+'|'.join(x for x,t in zip(words,bits) if t)+')$'
            assert [int(subprocess.run(['grep','-Eq',pat],input=x+'\n',text=True).returncode==0) for x in words]==bits
        # Robot twin is a duplicate room with a different absolute location.
        count[1]+=1
    h=copy.deepcopy(g)
    for node,(B,p) in zip(h,k['states'],strict=True):
        if 0 in B:node[0]=[]
    twin.append(json.dumps(h))
p=subprocess.run([sys.executable,'research/inquiry/engine.py'],input='\n'.join(twin)+'\n',text=True,capture_output=True,check=True)
assert len(p.stdout.splitlines())==len(twin)==72
assert all(json.loads(x)[0] is None for x in p.stdout.splitlines())
print('RESULT excluded twin errors',counts,'expanded refusals',len(twin))
