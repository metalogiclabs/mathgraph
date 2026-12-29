import random, secrets, sys, json, hashlib
from discover import learn, columns
from itertools import combinations
seed = sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
print("seed",seed,flush=True)
rng=random.Random(seed)
def check(T,O,model):
    codes,cols,out,cost=model
    # Independent reachable product, including shortest discrepancy.
    paths={(0,0):()}
    q=[(0,0)]
    for u,v in q:
        if O[u]!=out[v]:
            return ['wrong',list(paths[u,v]),len(q)]
        for a,t in enumerate(T[u]):
            pair=t,cols[codes[a]][v]
            if pair not in paths:
                q.append(pair)
                paths[pair]=paths[u,v]+(a,)
    assert len({v for u,v in q})==len(out)
    # Backwards distinguishability, independent of learner partition.
    pairs=list(combinations(range(len(out)),2))
    sep={(i,j) for i,j in pairs if out[i]!=out[j]}
    for _ in out:
        for i,j in pairs:
            if any(tuple(sorted((c[i],c[j]))) in sep for c in cols):
                sep.add((i,j))
    assert len(sep)==len(pairs) and len(set(cols))==len(cols)
    return ['exact',len(cols),len(out),len(q),cost]

def trial(T,O):
    def query(w):
        s=0
        for a in w:
            s=T[s][a]
        return O[s]
    model=learn(range(len(T[0])),query)
    return check(T,O,model)

results=[]
for _ in range(128):
    n=rng.randrange(3,14)
    k=rng.randrange(2,6)
    aliases=list(range(k))+rng.choices(range(k),k=3)
    rng.shuffle(aliases)
    T=[ [row[a] for a in aliases] for row in [rng.choices(range(n),k=k) for i in range(n)] ]
    O=rng.choices(range(2),k=n)
    results.append(trial(T,O))
print("exact",sum(r[0]=='exact' for r in results),"of",len(results))
print("nonconstant exact",sum(r[0]=='exact' and r[2]>1 for r in results))
print("failures",[(i,r) for i,r in enumerate(results) if r[0]!='exact'])
print("delayed control",trial([[min(i+1,7),0] for i in range(8)],[0]*7+[1]))
# Independent task: hidden partitions of anonymous scalar tuples.
passed=0
for _ in range(64):
    inds=rng.sample(range(9),3)
    def sample():
        x=[rng.randrange(4) for _ in range(9)]
        return x,len(set(x[i] for i in inds))
    fits=columns(*zip(*(sample() for i in range(256))))
    hold=[sample() for i in range(256)]
    passed+=bool(fits) and all(all(m.get(tuple(list(dict.fromkeys(x[j] for j in s)).index(x[i]) for i in s))==y for x,y in hold) for s,m in fits)
print("columns",passed,"of 64")
print("digest",hashlib.sha256(json.dumps(results).encode()).hexdigest())
