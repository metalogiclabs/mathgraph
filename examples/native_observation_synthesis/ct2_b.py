"""CT2-B exposed transfer probe. Not independent CT2 qualification.
Use the existing modular polynomial synthesis engine on three distinct
polynomial task families. Learn parity constraints from observations;
prove each constraint against a separate exact symbolic target.
"""
import experiment as e
import itertools as it
import json, time, pathlib, random, hashlib
from fractions import Fraction as F
import sympy as sp

X=sp.symbols('x0:9')
# Exposed, investigator-selected targets, not blinded tasks.
FAMILIES=[
 ('determinant',sp.det(sp.Matrix(3,3,X))),
 ('quadratic_energy',sum(x*x for x in X)),
 ('bilinear_pairing',sum(X[i]*X[i+3] for i in range(3))),
 ('cubic_mixed',X[0]*X[3]*X[6]+X[1]*X[4]*X[7]+X[2]*X[5]*X[8]),
]
FLIPS=[(i,) for i in range(9)]+[tuple(range(i,9,3)) for i in range(3)]+[tuple(range(3*i,3*i+3)) for i in range(3)]
def flip(x,cols): return tuple(-v if i in cols else v for i,v in enumerate(x))
def make_data(expr,seed):
    rng=random.Random(seed)
    oracle=sp.lambdify(X,expr,'math')
    base=[tuple(F(rng.randint(-3,3)) for _ in X) for _ in range(48)]
    rows=list(dict.fromkeys(base+[flip(x,c) for c in FLIPS for x in base]))
    # Existing fitter's dual shortcut assumes first 48 labels have squared
    # norm 48; use a custom exact linear solver below for general labels.
    return rows,[int(oracle(*x)) for x in rows]
def learn(rows,ys,candidates):
    lookup=dict(zip(rows,ys)); found=[]; checks=0
    for c in candidates:
        pairs=[(y,lookup[flip(x,c)]) for x,y in lookup.items() if flip(x,c) in lookup]
        checks+=len(pairs)
        if len(pairs)<48 or not any(a for a,b in pairs): continue
        for sign in (1,-1):
            if all(b==sign*a for a,b in pairs):
                found.append((c,sign)); break
    return found,checks
def verify_policy(expr,rules):
    return all(sp.expand(expr.subs({X[j]:-X[j] for j in c},simultaneous=True)-s*expr)==0 for c,s in rules)
def solve(rows,ys,rules,expr):
    # Reuse original term enumeration, monomial evaluation and rational
    # reconstruction. General-label modular fitting with exact certification.
    import numpy as np
    counts=[]; p=e.P
    for degree in range(4):
        ts=[t for t in e.terms(degree) if all((-1)**sum(j in c for j in t)==s for c,s in rules)]
        counts.append(len(ts))
        a=np.array([[e.mod(e.mon(x,t)) for t in ts]+[y%p] for x,y in zip(rows,ys)],dtype=np.int64)
        r=0;piv=[]
        for j in range(len(ts)):
            ids=np.flatnonzero(a[r:,j])
            if not len(ids): continue
            k=int(ids[0])+r;a[[r,k]]=a[[k,r]]
            a[r]=a[r]*pow(int(a[r,j]),-1,p)%p
            col=a[:,j].copy();col[r]=0;a=(a-col[:,None]*a[r])%p
            piv.append(j);r+=1
        if np.any(a[r:,-1]):continue
        coeff=[F(0)]*len(ts)
        for i,j in enumerate(piv):coeff[j]=e.reconstruct(a[i,-1])
        candidate=sum(sp.Rational(c)*e.mon(X,t) for t,c in zip(ts,coeff) if c)
        if sp.expand(candidate-expr)==0:
            return dict(columns=counts,total_columns=sum(counts),degree=degree,expression=str(candidate))
    raise AssertionError('No exact capability')
def run():
    # Matched arms independently learn and retain useful candidate order.
    # No symmetry is inherited without being rediscovered and certified.
    states={a:list(FLIPS) for a in ('retained','informed','withdrawn','restored')}
    stages=[]
    for i,(name,expr) in enumerate(FAMILIES):
        rows,ys=make_data(expr,93731+i)
        results={}
        for arm in ('fixed','retained','informed','withdrawn','restored'):
            start=time.perf_counter(); cpu=time.process_time()
            if arm=='fixed': rules=[];checks=0
            else:
                order=list(FLIPS) if arm=='withdrawn' else states[arm]
                rules,checks=learn(rows,ys,order)
                assert verify_policy(expr,rules)
                # Retain ordering of productive transformations. All arms
                # still inspect every candidate, preserving equal information.
                used=[c for c,s in rules]
                states[arm]=used+[c for c in FLIPS if c not in used]
            result=solve(rows,ys,rules,expr)
            result.update(wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,policy_checks=checks,rule_count=len(rules),policy_bytes=len(json.dumps(rules)),state_bytes=len(json.dumps(states.get(arm,[]))))
            results[arm]=result
        assert len({r['expression'] for r in results.values()})==1
        assert results['retained']['columns']==results['restored']['columns']==results['informed']['columns']
        stages.append(dict(family=name,rows=len(rows),arms=results))
    receipt=dict(scope='exposed cross-family mechanism probe; no independent CT2 admission',source_sha256=e.digest(__file__),base_sha256=e.digest(e.__file__),stages=stages,ct2='UNKNOWN',limitations=['targets and symmetry grammar investigator-selected','symbolic oracle is exposed to verifier','informed arm can retain the same state','no Triskelion/Nucleus integration','no full lifecycle economic accounting','restoration is matched replay rather than persisted withdrawal'])
    pathlib.Path('ct2_b_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':run()
