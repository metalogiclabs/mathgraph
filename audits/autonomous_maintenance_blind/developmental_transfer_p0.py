"""Deterministic four-policy calibration. Protocol: Git commit 3259cdf5.
Native library executions, separate induced representation-loss adapters.
No automatic repair, independently blind investigator, or full qualification claim.
"""
import collections, hashlib, inspect, json, pathlib, platform, random, sys, time, warnings
import importlib.metadata as metadata
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import confusion_matrix

SEED = 20261209
P = [0,8,16,23,24,25,31,40,51,52,53,54,60,62]
OFFSETS = [-3,-1,0,1,3]
GAPS = [1,2,3,7,31,257,4097]
N = 16
CONTROLS = [(0,1,0),(-3,-1,-2,-3),(5,5,5),(4,-4,0,4)]
ARMS = ('A','B','C','D')
MODES = ('native','float64_adapter','float32_adapter','translate7')

def pool():
    groups = []
    for s in [-1,1]:
        for p in P:
            g = []
            for o in OFFSETS:
                for d in GAPS:
                    a = s*2**p+o
                    g.append(dict(sign=s,p=p,offset=o,gap=d,x=(a+d,a,a+d,a+2*d,a)))
            groups.append(g)
    r = random.Random(SEED)
    for g in groups: r.shuffle(g)
    r.shuffle(groups)
    out=[]; seen=set()
    for k in range(len(groups[0])):
        for g in groups:
            e=g[k]
            if e['x'] not in seen:
                seen.add(e['x']); out.append(e)
    return out

def collision(x, converter):
    return len({int(converter(v)) for v in x}) < len(set(x))

def select(arm):
    entries=pool()
    if arm=='B':
        entries=sorted(entries,key=lambda e:not(e['p']==53 and e['gap']==1 and e['offset'] in (0,1,-1)))
    if arm=='C':
        def priority(e):
            x=e['x']
            if collision(x,float): return 0
            if collision(x,np.float32): return 1
            return 2
        entries=sorted(entries,key=priority)
    return entries[:N]

def dense(x):
    return [sorted(set(x)).index(v)+1 for v in x]

def dense_independent(x):
    # Count smaller first occurrences without sorting or a hash set.
    return [1+sum(w<v and w not in x[:j] for j,w in enumerate(x)) for v in x]

def matrix(x):
    labels=sorted(set(x)); idx={v:i for i,v in enumerate(labels)}
    out=[[0]*len(labels) for _ in labels]
    for a,b in zip(x,x[1:]+x[:1]): out[idx[a]][idx[b]]+=1
    return out

def matrix_independent(x):
    labels=[v for j,v in enumerate(x) if v not in x[:j]]
    labels.sort()
    return [[sum(x[k]==a and x[(k+1)%len(x)]==b for k in range(len(x))) for b in labels] for a in labels]

def oracle(name,x):
    if name=='sklearn_confusion_matrix':
        a,b=matrix(x),matrix_independent(x)
    else:
        a,b=dense(x),dense_independent(x)
    assert a==b,(name,x,a,b)
    return a

def numpy_unique(x): return (np.unique(x,return_inverse=True)[1]+1).tolist()
def pandas_rank(x): return pd.Series(x).rank(method='dense').tolist()
def scipy_rank(x): return rankdata(x,method='dense').tolist()
def sklearn_confusion(x): return confusion_matrix(x,np.roll(x,-1),labels=np.unique(x)).tolist()

TARGETS={'numpy_unique':(numpy_unique,np.unique), 'pandas_rank':(pandas_rank,pd.Series.rank), 'scipy_rank':(scipy_rank,rankdata), 'sklearn_confusion_matrix':(sklearn_confusion,confusion_matrix)}

def transform(x,mode):
    if mode=='float64_adapter': return tuple(int(float(v)) for v in x)
    if mode=='float32_adapter': return tuple(int(np.float32(v)) for v in x)
    if mode=='translate7': return tuple(v+7 for v in x)
    return x

def invoke(name,x,mode):
    expected=oracle(name,x); y=transform(x,mode)
    t=time.perf_counter_ns()
    try:
        with warnings.catch_warnings(record=True) as ws:
            warnings.simplefilter('always')
            got=TARGETS[name][0](np.asarray(y,dtype=np.int64))
        return dict(status='PASS' if got==expected else 'MISMATCH',expected=expected,got=got,transformed=y,warnings=[str(w.message) for w in ws],native_ns=time.perf_counter_ns()-t)
    except Exception as ex:
        return dict(status='UNKNOWN',expected=expected,transformed=y,error=type(ex).__name__+': '+str(ex),native_ns=time.perf_counter_ns()-t)

def main():
    result=dict(protocol='3259cdf5d7e3e7ace7bda3b35087a02d4c671321',python=sys.version,platform=platform.platform(),versions={p:metadata.version(p) for p in ('numpy','pandas','scipy','scikit-learn')},source_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),pool_count=len(pool()),sources={},plans={},rows=[],controls=[],repeats=[])
    for name,(_,fn) in TARGETS.items():
        f=pathlib.Path(inspect.getsourcefile(inspect.unwrap(fn)))
        result['sources'][name]=dict(path=str(f),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),doc=inspect.getdoc(fn))
    for arm in ARMS:
        t=time.perf_counter_ns(); plan=select(arm); elapsed=time.perf_counter_ns()-t
        assert len(plan)==N and len({e['x'] for e in plan})==N
        result['plans'][arm]=dict(planning_ns=elapsed,selected=[dict(e,q64=collision(e['x'],float),q32=collision(e['x'],np.float32)) for e in plan])
    assert result['plans']['A']['selected']==result['plans']['D']['selected']
    # Independently validate both exact oracles across the entire finite design.
    for e in pool():
        for name in TARGETS: oracle(name,e['x'])
    result['oracle_crosschecks']=len(pool())*len(TARGETS)
    # Alternate arm order by target to reduce consistent ordering effects.
    for j,name in enumerate(TARGETS):
        order=ARMS[j:]+ARMS[:j]
        for arm in order:
            for mode in MODES:
                for e in result['plans'][arm]['selected']:
                    x=e['x']; row=dict(arm=arm,target=name,mode=mode,x=x,**invoke(name,x,mode))
                    result['rows'].append(row)
            for x in CONTROLS:
                result['controls'].append(dict(arm=arm,target=name,x=x,**invoke(name,x,'native')))
    seen=set()
    for row in result['rows']:
        if row['mode']=='native' and row['status']=='MISMATCH':
            key=row['target'],row['x']
            if key not in seen:
                seen.add(key)
                for trial in range(3):
                    result['repeats'].append(dict(target=key[0],x=key[1],trial=trial,**invoke(key[0],key[1],'native')))
    result['summary']={}
    for arm in ARMS:
        s={}
        for mode in MODES:
            rows=[r for r in result['rows'] if r['arm']==arm and r['mode']==mode]
            s[mode]=dict(counts=dict(collections.Counter(r['status'] for r in rows)),subjects_with_mismatch=len({r['target'] for r in rows if r['status']=='MISMATCH'}),native_ns=sum(r['native_ns'] for r in rows))
        s['protected']=dict(collections.Counter(r['status'] for r in result['controls'] if r['arm']==arm))
        s['q64']=sum(e['q64'] for e in result['plans'][arm]['selected']); s['q32']=sum(e['q32'] for e in result['plans'][arm]['selected'])
        result['summary'][arm]=s
    out=pathlib.Path(__file__).with_name('result.json')
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(pool=result['pool_count'],oracle_crosschecks=result['oracle_crosschecks'],summary=result['summary'],repeat_count=len(result['repeats']),plan_ns={k:v['planning_ns'] for k,v in result['plans'].items()}),indent=2))
if __name__=='__main__': main()
