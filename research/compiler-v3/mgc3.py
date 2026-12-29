"""Search for a reusable linear expression dictionary. No workload-specific identities."""
from collections import Counter
from itertools import combinations
from math import gcd
import json,sys,time
from pathlib import Path

def cost(r):
    return max(0,len(r)-1)+sum(abs(c)>1 for c in r.values())

def clean(pairs):
    r=Counter()
    for i,c in pairs:r[i]+=c
    return {i:c for i,c in r.items() if c}

def replace(r,i,j,a,b,z):
    # Exact decomposition t*(a*u+b*v) plus an automatically determined residual.
    before=cost(r)
    best=(before,r)
    if i not in r or j not in r:return best
    for t in {r[i]//a,r[j]//b}:
        if not t:continue
        x=dict(r)
        x[i]-=t*a
        x[j]-=t*b
        x[z]=t
        x={k:v for k,v in x.items() if v}
        c=cost(x)
        if c<best[0]:best=(c,x)
    return best

def search(n,raw):
    rows=[clean(r) for r in raw]
    defs=[]
    tested=0
    for step in range(48):
        z=n+len(defs)
        # Generate candidate directions from observed coefficients including
        # cross-output pairs. No fixed list of target expressions.
        pairs={}
        for r in rows:
            for i,j in combinations(sorted(r),2):
                a,b=r[i],r[j]
                g=gcd(a,b)*(1 if a>0 else -1)
                pairs.setdefault((i,j),[]).append((a//g,b//g))
        best=None
        for (i,j),terms in pairs.items():
            if len(terms)<2:continue
            candidates=set(terms)
            for a,b in terms:
                candidates.update(((1,1),(1,-1),(a,1),(a,-1),(1,b)))
            for a,b in sorted(candidates):
                tested+=1
                gain=-cost({i:a,j:b})
                for r in rows:
                    if i in r and j in r:
                        gain+=cost(r)-replace(r,i,j,a,b,z)[0]
                if gain>0 and (best is None or gain>best[0]):
                    best=(gain,i,j,a,b)
        if best is None:break
        _,i,j,a,b=best
        defs.append({i:a,j:b})
        rows=[replace(r,i,j,a,b,z)[1] for r in rows]
    return defs,rows,tested

def form(r,env,lean=False):
    if not r:return '0'
    def term(i,c):
        x=env[i]
        if c==1:return x
        if c==-1:return '(-'+x+')'
        return f'(({c}) * {x})'
    return '('+' + '.join(term(i,c) for i,c in sorted(r.items()))+')'

def check_range(n,ds,rows):
    bounds=[255]*n
    for r in ds+rows:
        b=sum(abs(c)*bounds[i] for i,c in r.items())
        if b>=2**31 or any(abs(c)>=2**31 for c in r.values()):
            raise OverflowError('refusing int32 arithmetic outside proven range')
        bounds.append(b)
    return max(bounds)

def compile_one(tag,n,raw):
    assert n>0 and raw and all(r and all(type(i)==type(c)==int and 0<=i<n and abs(c)<=32767 for i,c in r)
                                and sum(abs(c) for i,c in r)*255<2**31 for r in raw)
    ds,rows,tested=search(n,raw)
    direct=[clean(r) for r in raw]
    bound=check_range(n,ds,rows)
    c=[]
    for name,defs,outs in [('direct',[],direct),('v3',ds,rows)]:
        c.append(f'static inline void {name}_{tag}(const uint8_t*x,uint8_t*y){{')
        names=[f'x[{i}]' for i in range(n)]
        for k,d in enumerate(defs):
            c.append(f'const int t{k}={form(d,names)};')
            names.append(f't{k}')
        for k,r in enumerate(outs):
            c.append(f'y[{k}]=finish({form(r,names)});')
        c.append('}')
    v=[f'(x {i})' for i in range(n)]
    expr=v.copy()
    for d in ds:expr.append(form(d,expr))
    proofs=[]
    for k,r in enumerate(rows):
        orig=' + '.join(f'(({a}) * (x {i}))' for i,a in raw[k])
        proofs.append(f'theorem proof_{tag}_{k} (x : Nat → Int) (f : Int → Int) : f ({orig}) = f {form(r,expr)} := by\n  apply congrArg f\n  omega')
    note=dict(n=n,m=len(raw),tested=tested,defs=ds,rows=rows,bound=bound,
              direct=sum(map(cost,direct)),optimized=sum(map(cost,ds+rows)))
    return '\n'.join(c), '\n'.join(proofs),note

if __name__=='__main__':
    graphs=json.loads(Path(sys.argv[1]).read_text())
    header=['#pragma once','#include <stdint.h>',
            'static inline uint8_t finish(int s){int t=(s+64)>>7;return t<0?0:t>255?255:t;}']
    proofs=['import Std','set_option maxHeartbeats 2000000']
    plans=[]
    started=time.perf_counter_ns()
    for j,(n,raw) in enumerate(graphs):
        c,p,note=compile_one(j,n,raw)
        assert note['bound']<=2**31-65
        header.append(c)
        proofs.append(p)
        plans.append(note)
    Path('compiled.h').write_text('\n'.join(header))
    Path('Proof.lean').write_text('\n'.join(proofs)+'\n#print axioms proof_0_0\n')
    Path('plans.json').write_text(json.dumps(plans))
    print('synthesis_ns',time.perf_counter_ns()-started)
    print('summary',len(plans),'changed',sum(p['optimized']<p['direct'] for p in plans),
          'tried',sum(p['tested'] for p in plans),'invented',sum(len(p['defs']) for p in plans),
          'scores',sum(p['direct'] for p in plans),sum(p['optimized'] for p in plans))
