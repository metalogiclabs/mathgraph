"""Replay the pinned generator and test new machines after the planner is frozen."""
import sys, secrets, random, hashlib, json, subprocess, contextlib, io
seed=sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
print('seed',seed,flush=True)
sys.argv[1:]=['243804af655350e2b346999a108671ed']
with contextlib.redirect_stdout(io.StringIO()):
    import trial
    check=trial.check
    captured=[]
    def capture(T,O,m):
        captured.append((T,O))
        return check(T,O,m)
    trial.check=capture
    import blind
    trial.check=check
assert hashlib.sha256(json.dumps(blind.receipts).encode()).hexdigest()=='c72c6c40b9d92aaa925a6085a5c871027199851f5cfd2b8daafb4168bb88723b'
from experiment import invent,recover
from itertools import chain
from collections import Counter
receipts=[]
def qualify(group,T,O,terminal_only):
    k=len(T[0])
    def observe(w):
        s=0
        for a in w:
            s=T[s][a]
        return O[s],s!=0
    def evaluate(w):
        if w is None: return ['unknown']
        assert observe(w)[0]
        model=recover(range(k),lambda x:observe(x)[0],w)
        result=check(T,O,model)
        return [result[0],result,model]
    w,bits=invent(range(k),observe)
    assisted=evaluate(w)
    count=0
    plain=['skipped']
    if terminal_only:
        payload=' '.join(map(str,chain([len(T),k],*T,O)))
        ans=subprocess.check_output(['./probe'],input=payload,text=True).split()
        if ans[0]=='unknown': plain=['unknown']
        else:
            count=int(ans[0])
            candidate=tuple(map(int,ans[1:]))
            plain=evaluate(candidate)
            if group=='original':
                assert w==candidate
                print('original',len(w),count,bits,assisted[1],plain[0],flush=True)
    receipts.append((group,w,bits,assisted,count,plain))
for (T,O),(result,_,_) in zip(captured,blind.receipts,strict=True):
    if result[0]=='wrong': qualify('original',T,O,True)
assert len(receipts)==11
rng=random.Random(seed)
for i in range(96):
    k=2+i%3
    n=rng.randint(3,{2:17,3:11,4:9}[k])
    choices=[{rng.randrange(k)} for _ in range(n)]
    if i>=48:
        for c in choices:
            if rng.random()<0.4:c.add(rng.randrange(k))
    T=[[j+1 if a in c else 0 for a in range(k)] for j,c in enumerate(choices)]+[[0]*k]
    qualify('fresh' if i<48 else 'aliases',T,[0]*n+[1],True)
for i in range(48):
    k=rng.randrange(2,7)
    n=rng.randrange(25,81)
    T=[[j+1 if a==b else 0 for a in range(k)] for j,b in enumerate(rng.choices(range(k),k=n))]+[[0]*k]
    qualify('long',T,[0]*n+[1],False)
# Different topology: one experiment may not expose two distinct accepting histories.
for i in range(24):
    T=[[1,2,0],[3,0,0],[0,4,0],[0,0,0],[0,0,0]]
    for row in T[1:3]:rng.shuffle(row)
    qualify('fork',T,[0,0,0,1,1],True)
for g in dict.fromkeys(r[0] for r in receipts):
    rows=[r for r in receipts if r[0]==g]
    print('summary',g,len(rows),'terminal',Counter(r[5][0] for r in rows),'bit',Counter(r[3][0] for r in rows),
          'probe totals',sum(r[4] for r in rows),sum(r[2] for r in rows),
          'induction queries bit',sum(r[3][2][-1] for r in rows if len(r[3])==3))
print('receipt digest',hashlib.sha256(json.dumps(receipts).encode()).hexdigest())
