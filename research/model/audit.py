import json,random,re,sys
from pathlib import Path
from trial import tasks
from oracle import ABC

def audit(rx,d):
    m=d['model']
    ix={c:i for i,g in enumerate(d['groups']) for c in g}
    assert sorted(ix)==list(ABC) and sum(map(len,d['groups']))==len(ix)
    def follow(s,w):
        for c in w:s=m[s][1][ix[c]]
        return s
    assert [follow(0,w) for w in d['access']]==list(range(len(m)))
    # Independent Moore refinement. No calls to the equivalence oracle.
    classes=[q[0] for q in m]
    for _ in m:
        keys=[(b,tuple(classes[t] for t in row)) for b,row in m]
        ids={k:i for i,k in enumerate(dict.fromkeys(keys))}
        nxt=[ids[k] for k in keys]
        if len(set(nxt))==len(set(classes)):break
        classes=nxt
    assert len(set(classes))==len(m)
    rng=random.Random(20261222)
    fresh={''.join(rng.choices(ABC,k=rng.randrange(1,50))) for _ in range(512)}
    for w in d['access']:
        fresh.update(w+c for c in ABC)
        fresh.update(w+t for t in d['tests'])
        fresh.update(w+c*128 for c in ' a0')
    for w,b in d["queries"].items():
        if b:
            for _ in range(8):fresh.add("".join(rng.choice(d["groups"][ix[c]]) for c in w))
            for j,c in enumerate(w):fresh.add(w[:j]+c*4+w[j:])
    fresh-=set(d['queries'])
    for w in fresh:
        assert m[follow(0,w)][0]==bool(rx.fullmatch(w)),repr(w)
    for w,b in d['queries'].items():
        assert m[follow(0,w)][0]==b==bool(rx.fullmatch(w))
    return len(fresh),sum(rx.fullmatch(w)!=None for w in fresh)

def machine(M):return '['+','.join(f'({b},{edges})' for b,edges in M)+']'
if __name__=='__main__':
    lines=['import Model','set_option maxHeartbeats 16000000','set_option maxRecDepth 16384']
    data=json.loads(Path('models.json').read_text())
    for i,((tag,d),(name,rx)) in enumerate(zip(data,tasks(sys.argv[1]),strict=True)):
        assert name==tag
        if 'unknown' in d:continue
        print(tag,*audit(rx,d))
        k=len(d['groups'])
        r=str([tuple(pair) for pair in d['relation']])
        lines.extend([f'def m{i} : Machine := '+machine(d['model']),f'def n{i} : Machine := '+machine(d['ref']),
         f'def r{i} : List (Nat × Nat) := {r}',
         f'theorem ok{i} : check n{i} m{i} {k} r{i} = true := by decide +kernel',
         f'theorem all{i} (w : List Nat) (h : ∀ a ∈ w, a < {k}) : run n{i} 0 w = run m{i} 0 w := equivalent _ _ _ _ ok{i} w h',
         f'#print axioms all{i}'])
    Path('Certificates.lean').write_text('\n'.join(lines)+'\n')
