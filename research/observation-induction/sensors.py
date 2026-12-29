"""Separate synthetic fixtures, frozen planner and independent scoring."""
from itertools import product
import random,sys,hashlib,json,secrets,collections,io,contextlib
from synthesize import learn, solve
seed=sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
print('seed',seed,flush=True)
rng=random.Random(seed)
cube=list(product((0,1),repeat=6))
def fixture(kind):
    axes=rng.sample(range(6),6)
    flip=rng.randrange(2)
    if kind=='one':
        return {x:x[axes[0]]^flip for x in cube}
    if kind=='pair':
        return {x:x[axes[0]]^x[axes[1]]^flip for x in cube}
    if kind=='native':
        root=rng.choice(cube)
        return {x:int(x!=root) for x in cube}
    active=set(rng.sample(cube,32))
    return {x:int(x in active) for x in cube}

def calibrate(table):
    # Collect unlabelled first-step readings from short reset machines.
    # Every trial is fresh. No next action or hidden word enters learn().
    pools=[[x for x in cube if table[x]==v] for v in (0,1)]
    records={}
    prefix_calls=0
    for _ in range(4096):
        secret=rng.choices(range(3),k=3)
        T=[[j+1 if a==b else 0 for a in range(3)] for j,b in enumerate(secret)]+[[0]*3]
        codes=[rng.choice(pools[int(i!=0)]) for i in range(4)]
        for a in range(3):
            prefix_calls+=1
            records.setdefault(codes[T[0][a]],(T,a))
        if len(records)==64:break
    assert len(records)==64
    rows=list(records)
    def test(i,suffix):
        T,a=records[rows[i]]
        state=T[0][a]
        for b in suffix:state=T[state][b]
        return state==3
    rule,cost=learn(rows,list(product(range(3),repeat=2)),test)
    costs.append((prefix_calls,cost))
    cols,m=rule
    # Independent finite certificate: sufficiency + forced coordinates.
    for x in cube:
        assert m[tuple(x[i] for i in cols)]==table[x]
    required=set()
    for x in cube:
        for y in cube:
            if table[x]!=table[y] and sum(a!=b for a,b in zip(x,y))==1:
                required.add(next(i for i in range(6) if x[i]!=y[i]))
    assert required==set(cols)
    return rule,cost

costs=[]
panels=[]
for kind in ['native','one','pair','random']:
    for _ in range(8):
        table=fixture(kind)
        rule,cost=calibrate(table)
        panels.append((kind,table,rule,cost))
lock=hashlib.sha256(repr([(c,sorted(m.items())) for _,_,(c,m),_ in panels]).encode()).hexdigest()
print('lock',lock,'calibration terminal',sum(p[-1] for p in panels),'raw bits',sum(x for x,y in costs)*6,flush=True)
print('acquisition',sum(x for x,y in costs),'first panel',costs[0])
print('width',collections.Counter((k,len(r[0])) for k,t,r,c in panels))
# No long target used to fit. Fresh seed sampled only after the lock.
draw=sys.argv[2] if len(sys.argv)>2 else secrets.token_hex(16)
print('draw',draw,flush=True)
rng=random.Random(draw)
sys.argv[1:]=['243804af655350e2b346999a108671ed']
with contextlib.redirect_stdout(io.StringIO()):
    import trial
    check=trial.check
    old=[]
    def save(T,O,m):
        old.append((T,O))
        return check(T,O,m)
    trial.check=save
    import blind
    trial.check=check
assert hashlib.sha256(json.dumps(blind.receipts).encode()).hexdigest()=='c72c6c40b9d92aaa925a6085a5c871027199851f5cfd2b8daafb4168bb88723b'
from experiment import recover
results=[]
def score(group,T,O,panel,live,shift=False):
    kind,table,rule,_=panel
    pools=[[x for x in cube if table[x]==v] for v in (0,1)]
    if kind=='native':
        # Injective renaming of actual finite states; zero is the reserved reset code.
        assert len(T)<=64
        codes=pools[0]+rng.sample(pools[1],len(T)-1)
    else:
        codes=[rng.choice(pools[int(i in live)]) for i in range(len(T))]
    if shift:
        codes=[rng.choice(pools[int(i not in live)]) for i in range(len(T))]
    actions=range(len(T[0]))
    def state(w):
        s=0
        for a in w:s=T[s][a]
        return s
    def read(w,cols):
        s=state(w)
        return O[s],tuple(codes[s][i] for i in cols)
    w,q=solve(rule,actions,read)
    model=None
    verdict='unknown'
    if w is not None:
        model=recover(actions,lambda z:O[state(z)],w)
        verdict=check(T,O,model)[0]
    results.append((group,verdict,q,q*len(rule[0]),w,model))
for (T,O),(result,_,_) in zip(old,blind.receipts,strict=True):
    if result[0]=='wrong':
        score('original',T,O,panels[0],range(1,len(T)))
assert len(results)==11
for panel in panels:
    kind=panel[0]
    for j in range(8):
        k=rng.randrange(2,7)
        n=rng.randint(12,60 if kind=='native' else 100)
        word=rng.choices(range(k),k=n)
        trap=n+1
        miss=0 if kind=='native' or j%2==0 else trap
        T=[[i+1 if a==b else miss for a in range(k)] for i,b in enumerate(word)]
        T.append([0]*k)
        if miss:T.append([0]*k)
        O=[0]*len(T)
        O[n]=1
        score(kind+('-trap' if miss else ''),T,O,panel,range(1,n+1))
        if j==1 and kind!='native':
            score('shift',T,O,panel,range(1,n+1),True)
for name in dict.fromkeys(x[0] for x in results):
    rows=[x for x in results if x[0]==name]
    print('summary',name,collections.Counter(x[1] for x in rows),'queries',sum(x[2] for x in rows),'bits',sum(x[3] for x in rows),'model',sum(x[5][-1] for x in rows if x[5]))
assert lock==hashlib.sha256(repr([(c,sorted(m.items())) for _,_,(c,m),_ in panels]).encode()).hexdigest()
print('receipt digest',hashlib.sha256(json.dumps(results).encode()).hexdigest())
