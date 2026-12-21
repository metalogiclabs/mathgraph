"""Adaptive observation and exact suffix cover for prefix-emitting machines."""
import itertools
import json
import sys
from collections import deque
from .infer import apply


class Missing(Exception):
    pass


def cover(model, alphabet):
    # An unresolved pair has identical output so far. Each symbol either
    # separates it permanently or moves both current states forward.
    states = model["states"]
    pairs = list(itertools.combinations(range(len(states)), 2))
    if not pairs:
        return []
    start = tuple(pairs)
    queue = deque([(start, "")])
    seen = {start}
    witnesses = {}
    while queue:
        config, word = queue.popleft()
        for a in alphabet:
            nxt = []
            for pair in config:
                if pair is None:
                    nxt.append(None)
                    continue
                (i, x), (j, y) = [states[q]["step"][a] for q in pair]
                nxt.append(None if x != y else tuple(sorted((i, j))))
            key = tuple(nxt)
            if key in seen:
                continue
            if len(seen) >= 50000:
                raise ValueError("configuration limit")
            seen.add(key)
            queue.append((key, word+a))
            mask = sum(1 << j for j, p in enumerate(key) if p is None)
            if mask:
                witnesses.setdefault(mask, word+a)
    best = {0: (0, 0, ())}
    for mask, word in witnesses.items():
        for prev, (k, cost, words) in list(best.items()):
            score = (k+1, cost+len(word), words+(word,))
            if prev | mask not in best or score < best[prev | mask]:
                best[prev | mask] = score
            if len(best)>50000:
                raise ValueError("cover limit")
    goal = (1 << len(pairs))-1
    if goal not in best:
        raise ValueError("equivalent states")
    return list(best[goal][2])


def learn(alphabet, ask, probes=()):
    if not isinstance(alphabet,str) or not 1<=len(alphabet)<=6 or len(set(alphabet))!=len(alphabet):
        raise ValueError("expected distinct symbols")
    suffixes = list(dict.fromkeys([*alphabet,*probes]))
    cache = {}
    def read(w):
        if w not in cache:
            if len(cache)>=4096 or len(w)>64:
                raise ValueError("observation limit")
            y=ask(w)
            if not isinstance(y,str) or len(y)>1024:
                raise ValueError("invalid response")
            cache[w]=y
        return cache[w]
    def delta(p,s):
        prefix=read(p)
        y=read(p+s)
        if not y.startswith(prefix):
            raise ValueError("output retraction")
        return y[len(prefix):]
    def row(p):
        return tuple(delta(p,s) for s in suffixes)
    while True:
        reps = [""]
        ids = {row(""):0}
        states = []
        for p in reps:
            edges = {}
            for a in alphabet:
                sig = row(p+a)
                if sig not in ids:
                    if len(ids)>=12:
                        raise ValueError("state limit")
                    ids[sig]=len(reps)
                    reps.append(p+a)
                edges[a]=[ids[sig],delta(p,a)]
            states.append(dict(prefix=p,step=edges,final=""))
        model=dict(initial=read(""),states=states)
        error=next((x for x,y in cache.items() if apply(model,x)!=y),None)
        if error is None:
            return dict(status="CANDIDATE",authority="advisory",model=model,
                        experiments=cover(model,alphabet),queries=len(cache))
        old=len(suffixes)
        suffixes.extend(error[i:] for i in range(len(error)) if error[i:] not in suffixes)
        if len(suffixes)==old:
            raise ValueError("unresolved observation")


def suggest(data):
    if not isinstance(data,dict) or set(data)!={"alphabet","observations"}:
        raise ValueError("expected alphabet and observations")
    a=data["alphabet"]
    table=data["observations"]
    if not isinstance(a,str) or not isinstance(table,dict) or len(table)>4096 or any(
            len(x)>64 or not set(x)<=set(a) or not isinstance(y,str) or len(y)>1024
            for x,y in table.items()):
        raise ValueError("bad observations")
    def ask(x):
        if x not in table:
            raise Missing(x)
        return table[x]
    try:
        probes = {}
        while True:
            result = learn(a, ask, tuple(probes))
            conflicts = (x for x,y in table.items() if apply(result["model"],x)!=y)
            witness = min(conflicts, key=lambda x: (len(x), x), default=None)
            if witness is None:
                return result
            before = len(probes)
            for i in range(len(witness)):
                probes[witness[i:]] = None
            if len(probes) == before:
                raise ValueError("unresolved counterexample")
    except Missing as e:
        return dict(status="QUERY",authority="advisory",input=e.args[0])


def main():
    from .infer import unique
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:
            raise ValueError("input too large")
        print(json.dumps(suggest(json.loads(raw,object_pairs_hook=unique))))
        return 0
    except (ValueError,RecursionError) as exc:
        print(json.dumps(dict(status="UNKNOWN",error=str(exc))))
        return 2


if __name__=="__main__":
    sys.exit(main())
