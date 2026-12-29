"""Enumerate all informative next questions at every subcube.
Keep Pareto options for total tests, worst path and total visits."""
from functools import cache
import json,hashlib
from pathlib import Path
cost=json.loads(Path('prices.json').read_text())
assert len(cost)==32 and all(d!=f for d,f in cost)
labels=[int(f<d) for d,f in cost]
def bit(x,i):return (x>>(4-i))&1
@cache
def solve(s):
    if len({labels[x] for x in s})==1:return {(0,0,0):labels[s[0]]}
    options={}
    for i in range(5):
        a,b=[tuple(x for x in s if bit(x,i)==v) for v in [0,1]]
        if not a or not b:continue
        for (u,h,j),l in solve(a).items():
            for (v,k,n),r in solve(b).items():
                options.setdefault((1+u+v,1+max(h,k),len(s)+j+n),[i,l,r])
    return {t:p for t,p in options.items() if not any(q!=t and all(a<=b for a,b in zip(q,t)) for q in options)}
front=solve(tuple(range(32)))
score=min(front)
assert score[1]==min(t[1] for t in front)
policy=front[score]
def tree(t):
    if type(t)==int:return '(.leaf '+str(bool(t)).lower()+')'
    i,l,r=t
    return f'(.test .{"abcde"[i]} {tree(l)} {tree(r)})'
fit=['import Min','open V6','set_option maxHeartbeats 50000000',
     'def costs : List (Nat × Nat) := ['+','.join(f'({d},{f})' for d,f in cost)+']',
     'def rows : List Row := costs.zipIdx.map (fun p => (p.2,decide (p.1.2 < p.1.1)))',
     'example : costs.length = 32 := by decide +kernel',
     'def gate : Tree := '+tree(policy),
     'theorem sufficient : fits gate rows := checked _ _ (by decide +kernel)']
for mode,name,value in [('false','nodes',score[0]),('true','depth',score[1])]:
    fit.extend([f'theorem {name}Hit : measure {mode} gate = {value} := by decide +kernel',
                f'theorem {name}Min (q : Tree) (h : fits q rows) : measure {mode} gate ≤ measure {mode} q := by',
                f'  apply Nat.le_trans _ (lower {mode} {value} rows q h)',
                '  decide +kernel',f'#print axioms {name}Min'])
fit.append('#print axioms sufficient')
Path('Fit.lean').write_text('\n'.join(fit)+'\n')
b=json.dumps(policy).encode()
Path('policy.json').write_bytes(b)
print('fit',score,policy,solve.cache_info(),hashlib.sha256(b).hexdigest())
