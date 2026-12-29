"""MathGraph refinement over queries. All events are opaque hashable tokens."""
from itertools import product, combinations
from functools import lru_cache

def compress(rows):
    labels = {}
    return tuple(labels.setdefault(x, len(labels)) for x in rows)

def learn(tokens, oracle):
    ask = lru_cache(None)(oracle)
    alphabet = tuple(tokens)
    suffixes = [s for k in range(3) for s in product(alphabet, repeat=k)]
    # Expand each distinguishable history once. Fixed depth can miss delayed effects.
    ids, reps, edges, outputs = {}, [], [], []
    def add(w):
        key = tuple(ask(w+s) for s in suffixes)
        if key not in ids:
            if len(ids) >= 128:
                raise ValueError("state budget")
            ids[key] = len(ids)
            reps.append(w)
            outputs.append(key[0])
        return ids[key]
    add(())
    for w in reps:
        edges.append(tuple(add(w+(a,)) for a in alphabet))
    # MathGraph discover: refine by all one-step successors to stability.
    c = compress(outputs)
    while True:
        nxt = compress((c[i], tuple(c[j] for j in row)) for i,row in enumerate(edges))
        if nxt == c:
            break
        c = nxt
    states = [c.index(i) for i in range(max(c)+1)]
    cols = [tuple(c[edges[i][a]] for i in states) for a in range(len(alphabet))]
    code = compress(cols)
    return dict(zip(alphabet, code)), list(dict.fromkeys(cols)), [outputs[i] for i in states], ask.cache_info().misses

def columns(rows, labels):
    # Search increasingly large subsets under arbitrary renaming of values.
    for k in range(len(rows[0])+1):
        fits = []
        for s in combinations(range(len(rows[0])), k):
            table = {}
            for x,y in zip(rows, labels, strict=True):
                key = compress(x[i] for i in s)
                if table.setdefault(key,y) != y:
                    break
            else:
                fits.append((s, table))
        if fits:
            return fits
    return []
