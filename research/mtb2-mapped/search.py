"""Development only. Exhaust all 32 subsets, leaving one entire run out.
Rank by failed runs then pooled WAPE. Smallest within 1 percentage point
of the best pooled score at the best failure count. No holdout access.
"""
import numpy as np,openpyxl as xl,sys,json,hashlib,math,itertools,pathlib
root=pathlib.Path(sys.argv[1])
def table(name,sha):
    p=root/(name+'.xlsx')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
    it=xl.load_workbook(p,read_only=True,data_only=True).worksheets[0].iter_rows(min_row=2,values_only=True)
    names=[str(x).strip() for x in next(it)]
    return [dict(zip(names,row)) for row in it if any(x is not None for x in row)]
data=table('data','ab82069b7d3e1131d67233a44928b51019530ab395612d21755d9ec39141749c')
matrix=table('test-matrix','9cecc71e96b524b12f995eae889dd9370e7555a37a35d04e9437eecb80d9eaa2')
rows=[]
checks={}
mismatch=0
spread=[]
for d in data:
    w=[abs(d['RPM_'+str(i)])*math.pi/30*24.5/24 for i in range(1,5) if d['RPM_'+str(i)]]
    if not w:continue
    scale=d['RHO']*math.pi*(24.5/24)**2
    tags={str(m['Rotors']).strip().replace(' ','') for m in matrix if m['Run']==d['Run']}
    assert len(tags)==1
    tag=tags.pop()
    ids={'all':[1,2,3,4],'R4onR1':[1]}.get(tag) or [int(t[1:]) for t in tag.split(',')]
    y=sum(abs(d[f'Fz{i}_H']) for i in ids)
    mismatch+=int(ids!=[i for i in range(1,5) if d[f'RPM_{i}']])
    checks.setdefault(d['Run'],(ids,[]))[1].append([abs(d[f'{q}{i}_H']) for q in ['Fz','Mz'] for i in range(1,5)])
    if len(ids)==1:
        spread.append((max(w)/min(w))**2-1)
        w=[math.sqrt(sum(t*t for t in w)/len(w))]
    assert len(ids)==len(w)
    b={float(m['Blades']) for m in matrix if m['Run']==d['Run']}
    assert len(b)==1,b
    axial=d['VFPS']*math.sin(math.radians(d['Pitch']+d['Tilt']))
    edge=d['VFPS']*math.cos(math.radians(d['Pitch']+d['Tilt']))
    base=scale*sum(x*x for x in w)
    rows.append([d['Run'],y,base,scale*sum(w)*axial,scale*len(w)*edge**2,base*(b.pop()-2),base*(len(w)-1),scale*len(w)*axial**2])
r,y,*cols=np.array(rows).T
X=np.array(cols).T
R=np.unique(r)
assert len(y)==2024 and len(R)==43
names=['constant','axial','edge_squared','extra_blades','extra_active','axial_squared']
def score(p):
    err=np.abs(p-y)
    by={int(j):float(err[r==j].sum()/y[r==j].sum()) for j in R}
    return dict(failed=sum(v>.2 for v in by.values()),wape=float(err.sum()/y.sum()),by=by)
base=score(X[:,0]*.005)
print("RESULT map",mismatch,len(spread),max(spread),base['wape'],base['failed'])
for i in [0,4]:
    bad=[]
    for j,(ids,values) in checks.items():
        top=np.argsort(-np.median(values,axis=0)[i:i+4])[:len(ids)]+1
        if sorted(top)!=ids:bad.append((j,top.tolist(),ids))
    print("RESULT check",i,bad)
trials=[]
for mask in range(32):
    idx=[0]+[i for i in range(1,6) if mask & (1<<(i-1))]
    z=X[:,idx]
    p=np.zeros(len(y))
    for j in R:
        test=r==j
        p[test]=np.abs(z[test]@np.linalg.lstsq(z[~test],y[~test],rcond=None)[0])
    trials.append(dict(idx=idx,terms=[names[i] for i in idx],**score(p)))
best=min(trials,key=lambda t:(t['failed'],t['wape']))
ok=[t for t in trials if t['failed']==best['failed'] and t['wape']<=best['wape']+.01]
win=min(ok,key=lambda t:(len(t['idx']),t['wape'],t['idx']))
coef=np.linalg.lstsq(X[:,win['idx']],y,rcond=None)[0].tolist()
fixed={'terms':win['terms'],'coefficients':coef,'static_2blade_1rotor':abs(coef[0])}
print('RESULT',fixed,win['failed'],win['wape'], 'best',best['terms'],best['wape'],'constant',trials[0]['failed'],trials[0]['wape'])
print('RESULT remaining',[(j,round(v,4)) for j,v in win['by'].items() if v>.2], 'regressed',[j for j,v in win['by'].items() if v>.2>=base['by'][j]])
print('RESULT minima',[(k,min(t['failed'] for t in trials if len(t['idx'])==k)) for k in range(1,7)])
print("RESULT min",[(t['idx'],round(t['wape'],6)) for t in ok])
json.dump(dict(base=base,trials=trials,selected=win,model=fixed),open('development.json','w'))
