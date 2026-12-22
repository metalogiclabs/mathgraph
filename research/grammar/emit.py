import json
from pathlib import Path
def vec(w):return str(list(map(int,w)))
def arr(xs):return '['+','.join(xs)+']'
def opt(x):return 'none' if x is None else f'(some {x})'
def edge(x):return 'none' if x is None else f'(some ({vec(x[0])},{x[1]}))'
def reference(name,x):
    # Images of empty and of every possible final token.
    if name=='path':
        if x=='3':return '',['0','1','2','3']
        if x=='2':return '2',['','','22','']
        return x,[c+x for c in '0123']
    if x=='1':return '1',['2','11','21','31','41','4']
    return x,[c+x for c in '012345']
lines=['import Replay','open Synth','set_option maxRecDepth 8000','set_option maxHeartbeats 12000000']
for name in ['path','text']:
    m=json.load(open(name+'.json'))
    assert m['direction']==1 and not m['grammar']['initial']
    alphabet='012345'[:len(m['updates'])]
    G=[{c:v[1] for c,v in r['next'].items()} for r in m['grammar']['rules']]
    lines.append('def '+name+'G : Graph := '+arr(arr(opt(g.get(c)) for c in alphabet) for g in G))
    for a,T in zip(alphabet,m['updates']):
        assert not T['initial']
        R=T['rules']
        init,suf=reference(name,a)
        assert R[0]['end']==init
        states=[(0,0,0,'')]
        def consume(q,z):
            for i in z:q=G[q][i]
            return q
        for q,r,b,p in states:
            consume(b,R[r]['end'])
            for c,newq in G[q].items():
                z,newr=R[r]['next'][c]
                assert (p+c).startswith(z) and p+suf[int(c)]==z+R[newr]['end']
                s=(newq,newr,consume(b,z),(p+c)[len(z):])
                if s not in states:states.append(s)
                assert len(states)<100
        key=name+a
        lines.extend(['def '+key+'T : Table := '+arr('('+vec(r['end'])+','+arr(edge(r['next'].get(c)) for c in alphabet)+')' for r in R),
            'def '+key+'S : List Node := '+arr(f'⟨{q},{r},{b},{vec(p)}⟩' for q,r,b,p in states),
            f'theorem {key}Ok : check {name}G {key}T {vec(init)} {arr(map(vec,suf))} {key}S {len(alphabet)} = true := by decide +kernel',
            f'#print axioms {key}Ok'])
Path('Generated.lean').write_text('\n'.join(lines)+'\n')
