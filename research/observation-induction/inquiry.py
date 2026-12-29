"""Counterexample-guided discovery. Only membership and equivalence queries."""
from discover import compress
from functools import lru_cache

def induce(tokens, answer, counterexample):
    ask=lru_cache(None)(answer)
    tests=[()]
    for round_id in range(128):
        reps,ids,edges,out=[],{},[],[]
        def add(w):
            key=tuple(ask(w+s) for s in tests)
            if key not in ids:
                ids[key]=len(reps)
                reps.append(w)
                out.append(key[0])
            return ids[key]
        add(())
        for w in reps:
            edges.append([add(w+(a,)) for a in tokens])
        cols=list(zip(*edges))
        code=dict(zip(tokens,compress(cols)))
        actions=list(dict.fromkeys(cols))
        model=code,actions,out,ask.cache_info().misses
        bad=counterexample(model)
        if bad is None:
            return model,round_id
        # A failed word contains a suffix separating previously merged histories.
        tests.extend(bad[i:] for i in range(len(bad)) if bad[i:] not in tests)
    raise ValueError("inquiry budget")

def identify(T,O):
    def query(w):
        i=0
        for a in w:
            i=T[i][a]
        return O[i]
    def teacher(model):
        code,actions,out,_=model
        # DFS teacher returns one discrepancy, never the hidden graph.
        pending=[(0,0,())]
        seen=set()
        while pending:
            i,j,w=pending.pop()
            if (i,j) in seen:
                continue
            seen.add((i,j))
            if O[i]!=out[j]:
                return w
            for a,t in enumerate(T[i]):
                pending.append((t,actions[code[a]][j],w+(a,)))
    return induce(range(len(T[0])),query,teacher)
