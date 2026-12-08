"""Native observation synthesis, exposed development only."""
import hashlib, itertools as it, json, math, pathlib, subprocess, sys, time
from fractions import Fraction as F
import numpy as np, scipy, scipy.linalg, sympy as sp, cv2
from scipy.spatial.transform import Rotation
P=1000003; TOL=1e-12; ROOT=pathlib.Path(__file__).resolve().parent; CAP=ROOT/'capability.json'
def digest(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def write(p,x): pathlib.Path(p).write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def terms(d): return [t for k in range(d+1) for t in it.combinations_with_replacement(range(9),k)]
def mon(x,t): return math.prod(x[i] for i in t)
def data():
    rows=[]; labels=[]
    def pair(mat,den):
        nums=np.rint(mat*den).astype(int); assert np.max(np.abs(mat-nums/den))<TOL
        for sign in (1,-1):
            y=nums.copy(); y[:,0]*=sign
            rows.append(tuple(F(int(v),den) for v in y.ravel())); labels.append(sign)
    for perm in it.permutations(range(3)):
        for signs in it.product((-1,1),repeat=3):
            m=np.eye(3,dtype=int)[:,perm]*np.array(signs)
            if round(np.linalg.det(m))==1:
                pair(Rotation.from_quat(Rotation.from_matrix(m).as_quat()).as_matrix(),1)
    assert len(rows)==48
    rng=np.random.default_rng(739102)
    for _ in range(300):
        q=rng.integers(-12,13,size=4)
        while not q.any(): q=rng.integers(-12,13,size=4)
        pair(Rotation.from_quat(q).as_matrix(),int(q@q))
    return rows,labels
def mod(x): return x.numerator*pow(x.denominator,-1,P)%P
def reconstruct(v):
    for q in range(1,101):
        n=int(v)*q%P; n=n if n<=P//2 else n-P
        if abs(n)<=100: return F(n,q)
    raise ValueError('coefficient reconstruction exhausted')
def fit(rows,labels):
    start=time.perf_counter(); attempts=[]
    for d in range(4):
        ts=terms(d)
        dual=[sum(y*mon(x,t) for x,y in zip(rows[:48],labels[:48])) for t in ts]
        if all(v==0 for v in dual):
            assert sum(y*y for y in labels[:48])==48
            attempts.append(dict(degree=d,terms=len(ts),result='EXACT_INCONSISTENT',dual_dot_label=48)); continue
        a=np.array([[mod(mon(x,t)) for t in ts]+[y%P] for x,y in zip(rows,labels)],dtype=np.int64)
        r=0; piv=[]
        for j in range(len(ts)):
            ids=np.flatnonzero(a[r:,j])
            if not len(ids): continue
            k=int(ids[0])+r; a[[r,k]]=a[[k,r]]; a[r]=a[r]*pow(int(a[r,j]),-1,P)%P
            col=a[:,j].copy(); col[r]=0; a=(a-col[:,None]*a[r])%P; piv.append(j); r+=1
        if np.any(a[r:,-1]):
            attempts.append(dict(degree=d,terms=len(ts),result='MODULAR_INCONSISTENT')); continue
        cs=[F(0)]*len(ts)
        for i,j in enumerate(piv): cs[j]=reconstruct(a[i,-1])
        nz=[(t,c) for t,c in zip(ts,cs) if c]
        assert all(sum(c*mon(x,t) for t,c in nz)==y for x,y in zip(rows,labels))
        attempts.append(dict(degree=d,terms=len(ts),rank_mod_p=r,result='EXACT_TRAINING_MATCH',nonzero=len(nz)))
        return dict(degree=d,terms=[[list(t),str(c)] for t,c in nz]),attempts,time.perf_counter()-start
    raise ValueError('UNKNOWN: grammar exhausted')
def prove(cap):
    x,y,z,w=sp.symbols('x y z w'); d=x*x+y*y+z*z+w*w
    a=[d-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),d-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),d-2*(x*x+y*y)]
    if not isinstance(cap,dict) or cap.get('degree')!=3: return False
    ts=cap.get('terms',[])
    if not ts or len(ts)>220 or len({tuple(t) for t,c in ts})!=len(ts): return False
    for t,c in ts:
        if len(t)>3 or any(type(i)!=int or not 0<=i<9 for i in t) or abs(F(c))>100: return False
    for sign in (1,-1):
        b=[v*(sign if i%3==0 else 1) for i,v in enumerate(a)]
        expr=sum(sp.Rational(c)*mon(b,t)*d**(3-len(t)) for t,c in ts)
        if sp.expand(expr-sign*d**3)!=0: return False
    return True
def load():
    try:
        cap=json.loads(CAP.read_text()); return cap if prove(cap) else None
    except (OSError,ValueError,TypeError,KeyError,ZeroDivisionError): return None
def evaluate(cap,m):
    if cap is None or m.shape!=(3,3) or not np.isfinite(m).all() or np.max(np.abs(m.T@m-np.eye(3)))>TOL: return 'UNKNOWN'
    v=sum(float(F(c))*mon(m.ravel(),t) for t,c in cap['terms'])
    return 1 if abs(v-1)<TOL else -1 if abs(v+1)<TOL else 'UNKNOWN'
def holdout():
    cap=load()
    if cap is None: return {'status':'UNKNOWN','native_calls':0}
    result={}
    for name,seed in [('scipy.linalg.expm',824501),('cv2.Rodrigues',936403)]:
        c=dict(correct=0,conventional_correct=0,clean_false_alarms=0,old_detected_reflections=0,restored=0,native_calls=0)
        for v in np.random.default_rng(seed).uniform(-3,3,size=(64,3)):
            def native():
                c['native_calls']+=1
                if name=='cv2.Rodrigues': return cv2.Rodrigues(v)[0]
                x,y,z=v; return scipy.linalg.expm(np.array([[0,-z,y],[z,0,-x],[-y,x,0]]))
            m=native(); assert np.max(np.abs(m.T@m-np.eye(3)))<TOL
            for sign in (1,-1):
                b=m.copy(); b[:,0]*=sign; pred=evaluate(cap,b); det=np.linalg.det(b)
                assert abs(det-sign)<TOL
                c['correct']+=pred==sign; c['conventional_correct']+=int(abs(det-sign)<TOL)
                c['clean_false_alarms']+=sign==1 and pred!=1
                if sign==-1: c['old_detected_reflections']+=int(np.max(np.abs(b.T@b-np.eye(3)))>=TOL)
            c['restored']+=evaluate(cap,native())==1
        assert (c['correct'],c['conventional_correct'],c['clean_false_alarms'],c['old_detected_reflections'],c['restored'])==(128,128,0,0,64)
        result[name]=c
    assert evaluate(cap,np.zeros((3,3)))=='UNKNOWN'
    return result
def main():
    rows,labels=data(); cap,attempts,elapsed=fit(rows,labels)
    assert [v['result'] for v in attempts[:3]]==['EXACT_INCONSISTENT']*3
    assert prove(cap); write(CAP,cap); cap_hash=digest(CAP)
    refit,_,refit_elapsed=fit(rows,labels); assert cap==refit and prove(refit)
    def fresh(): return json.loads(subprocess.check_output([sys.executable,__file__,'--holdout'],text=True))
    first=fresh(); assert 'status' not in first
    saved=CAP.with_suffix('.withdrawn'); CAP.rename(saved)
    missing=fresh(); assert missing=={'status':'UNKNOWN','native_calls':0}
    write(CAP,{'degree':3,'terms':[[[],'1']]}); corrupt=fresh(); assert corrupt==missing
    CAP.unlink(); saved.rename(CAP); assert digest(CAP)==cap_hash
    restored=fresh(); assert first==restored
    import scipy.spatial.transform._rotation_cy as rot
    import scipy.linalg._matfuncs_expm as expm
    cvbin=next(pathlib.Path(cv2.__file__).parent.glob('cv2*.so'))
    binaries={str(p):digest(p) for p in [rot.__file__,expm.__file__,cvbin]}
    receipt=dict(scope='investigator-selected seeded native development only; no strict G2/G3',source_sha256=digest(__file__),versions=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,opencv=cv2.__version__),native_binaries_sha256=binaries,training_rows=len(rows),development_native_calls=324,auxiliary_from_matrix_calls=24,attempts=attempts,acquisition_seconds=elapsed,equal_information_refit_seconds=refit_elapsed,refit_matches=cap==refit,exact_symbolic_verification=True,capability_sha256=cap_hash,capability=cap,heldout=first,withdrawn=missing,invalid=corrupt,restoration=restored,reserved_holdouts_consumed=0)
    write(ROOT/'receipt.json',receipt); print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    if '--holdout' in sys.argv: print(json.dumps(holdout()))
    else: main()
