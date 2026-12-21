"""Only equality between opaque history outcomes is available."""
from itertools import permutations,product

def induce(n,observe,extend=True):
    # Breadth first, retaining one word per observed operation.
    cache={}
    def value(w):
        if w not in cache:cache[w]=observe(w)
        return cache[w]
    seeds=[(i,) for i in range(n)]
    if len(set(map(value,seeds)))!=n:raise ValueError('aliases')
    pool=[()]
    seen={value(())}
    def grow():
        for w in pool:
            if len(w)>=6:break
            for i in range(n):
                t=w+(i,)
                if value(t) not in seen:
                    seen.add(value(t))
                    pool.append(t)
                    if len(pool)>1500:return
    if extend:grow()
    def solve(raw):
        ops=list(raw)
        created=[]
        while len(ops)<=10:
            missing=None
            laws=[]
            for b in range(len(ops)):
                for a in range(b):
                    target=value(ops[b]+ops[a])
                    pairs=[(c,d) for c in range(b) for d in range(len(ops))
                           if value(ops[c]+ops[d])==target]
                    if not pairs:
                        missing=b,a
                        break
                    c,d=min(pairs,key=lambda cd:(cd[1]!=b,cd[0]>cd[1],cd))
                    laws.append([b,a,c,d])
                if missing:break
            if not missing:
                return dict(ops=ops,laws=laws,created=created)
            if not extend:return
            b,a=missing
            old=set(map(value,ops))
            fresh=next((t for d in [b]+[i for i in range(len(ops)) if i!=b]
                        for t in pool if value(t) not in old and value(t+ops[d])==target),None)
            if fresh is None:return
            created.append([ops[b],ops[a],fresh])
            ops.insert(b,fresh)
    for raw in permutations(seeds):
        answer=solve(raw)
        if answer:
            answer['queries']=len(cache)
            return answer
    return None

def update(m,state,action):
    # Store one exponent per invented or retained operator.
    ops=[tuple(op) for op in m['ops']]
    laws={(b,a):(c,d) for b,a,c,d in m['laws']}
    w=[i for i,count in enumerate(state) for _ in range(count)]+[ops.index((action,))]
    j=max(0,len(w)-2)
    steps=0
    while j+1<len(w):
        if w[j]<=w[j+1]:
            j+=1
        else:
            w[j:j+2]=laws[w[j],w[j+1]]
            j=max(0,j-1)
            steps+=1
            if steps>100000:raise ValueError('update budget')
    return [w.count(i) for i in range(len(ops))]
