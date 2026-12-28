"""Frozen public baseline. No fit or model selection. NASA/TM-20250004795 table 7.2.2.
Target: sum absolute hub Fz readings on spinning channels, lbf. Fixed illustrative
disk CT=.005. Diagnostic success criterion: WAPE <=20% in EACH run, complete
scores. No probability or uncertainty claim.
"""
import csv, math, json, sys, hashlib, pathlib, openpyxl
from collections import Counter
file=pathlib.Path(sys.argv[1])
assert hashlib.sha256(file.read_bytes()).hexdigest()=='ab82069b7d3e1131d67233a44928b51019530ab395612d21755d9ec39141749c'
def read():
    book=openpyxl.load_workbook(file,read_only=True,data_only=True)
    it=book.worksheets[0].iter_rows(min_row=2,values_only=True)
    names=[str(x).strip() for x in next(it)]
    for row in it:
        if any(x is not None for x in row):
            yield dict(zip(names,row))
    book.close()
def number(x):
    return type(x) in (int,float) and math.isfinite(x)
def predict(d):
    r=24.5/24
    rho=d['RHO']
    rpm=[d['RPM_'+str(i)] for i in range(1,5)]
    if not number(rho) or rho<=0 or not all(number(x) or x in (None,'','-','--','N/A') for x in rpm):
        return None
    speeds=[x for x in rpm if number(x) and x!=0]
    if not speeds:return None
    return .005*rho*math.pi*r*r*sum((x*math.pi*r/30)**2 for x in speeds)
pred={}
for row in read():
    k=(row['Run'],row['Point'])
    assert k not in pred
    pred[k]=predict({x:row[x] for x in ['RHO','RPM_1','RPM_2','RPM_3','RPM_4']})
assert len(pred)==2235 and len(set(k[0] for k in pred))==47
with open('predictions.csv','w') as stream:
    csv.writer(stream).writerows((a,b,v) for (a,b),v in pred.items())
print('FROZEN',hashlib.sha256(pathlib.Path('predictions.csv').read_bytes()).hexdigest(),flush=True)
scores={}
reasons=Counter()
for row in read():
    a,b=row['Run'],row['Point']
    s=scores.setdefault(str(a),[0,0,0.,0.,0.,0.])
    s[0]+=1
    p=pred[a,b]
    if p is None:
        reasons['inputs_or_no_spin']+=1
        continue
    obs=[row[f'Fz{i}_H'] for i in range(1,5) if number(row[f'RPM_{i}']) and row[f'RPM_{i}']!=0]
    if not all(map(number,obs)):
        reasons['missing_force']+=1
        continue
    y=sum(map(abs,obs))
    s[1]+=1
    s[2]+=abs(p-y)
    s[3]+=y
    s[4]+=p-y
    s[5]+=(p-y)**2
json.dump(scores,open('scores.json','w'))
print('RESULT missing',dict(reasons))
print('RESULT columns run,rows,scored,sum absolute error,sum observed,bias sum,squared error sum')
for a,s in scores.items():print('ROW',a,*s)
