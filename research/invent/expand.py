"""Relax the greedy order. Re-solve the whole symbol order after every invention."""
from itertools import permutations
def extend(n,observe):
    cache={}
    def value(w):
        if w not in cache:cache[w]=observe(w)
        return cache[w]
    atoms=[(i,) for i in range(n)]
    pool=[()]
    seen={value(())}
    for t in pool:
        if len(t)==6:break
        for u in atoms:
            if value(t+u) not in seen:
                pool.append(t+u)
                seen.add(value(t+u))
                if len(pool)>1500:return None
    created=[]
    while len(atoms)<=7:
        # Cost is the number of pair equations still missing.
        def gaps(order):
            result=[]
            available={}
            rules=[]
            for b,q in enumerate(order):
                for a,p in enumerate(order[:b]):
                    x=value(q+p)
                    if x in available:rules.append([b,a,*available[x]])
                    else:result.append((q,p))
                for i,t in enumerate(order):available.setdefault(value(q+t),(b,i))
            return result,rules
        best=None
        for order in permutations(atoms):
            missing,rules=gaps(order)
            if not missing:
                return dict(ops=order,laws=rules,created=created,queries=len(cache))
            if best is None or len(missing)<len(best):best=missing
        old=set(map(value,atoms))
        opts={}
        for q,p in best:
            for d in atoms:
                for t in pool:
                    if value(t) not in old and value(t+d)==value(q+p):
                        opts.setdefault(t,(q,p,t))
        if not opts or len(atoms)>=7:return None
        def score(t):
            return min(len(gaps(o)[0]) for o in permutations(atoms+[t])),len(t),t
        cand=opts[min(opts,key=score)]
        created.append(cand)
        atoms.append(cand[2])
    return None
