"""Independent XML parser, decimal calculation in SI, recompute each run."""
import sys,zipfile,xml.etree.ElementTree as E,re,csv,json,math
from decimal import Decimal as D
from collections import defaultdict
from pathlib import Path
z=zipfile.ZipFile(sys.argv[1])
ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
words=[''.join(t.text or '' for t in s.iter(ns+'t')) for s in E.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
def decode(c):
    x=c.findtext(ns+'v')
    if c.get('t')=='s':return words[int(x)]
    if c.get('t')=='inlineStr':return ''.join(t.text or '' for t in c.iter(ns+'t'))
    return D(x) if x and c.get('t','n')=='n' else x
def rows():
    for _,r in E.iterparse(z.open('xl/worksheets/sheet1.xml')):
        if r.tag!=ns+'row':continue
        a={re.sub('[0-9]','',c.get('r')):decode(c) for c in r.findall(ns+'c')}
        if int(r.get('r'))==2:cols={str(v).strip():k for k,v in a.items()}
        if int(r.get('r'))>2 and any(x is not None for x in a.values()):yield {name:a.get(k) for name,k in cols.items()}
        r.clear()
pi=D('3.141592653589793238462643383')
radius=D('0.31115')
ft=D('0.3048')
lbf=D('4.4482216152605')
p={(D(a),D(b)):D(v) if v else None for a,b,v in csv.reader(open('predictions.csv'))}
runs=defaultdict(list)
count=0
for d in rows():
    a,b=d['Run'],d['Point']
    q=p.pop((a,b))
    runs[a].append(None)
    rpm=[d[f'RPM_{i}'] for i in (1,2,3,4)]
    active=[i for i,x in enumerate(rpm) if isinstance(x,D) and x]
    if not active or not isinstance(d['RHO'],D) or d['RHO']<=0 or any(not isinstance(x,D) and x not in (None,'','-','--','N/A') for x in rpm):
        assert q is None
        continue
    rho=d['RHO']*lbf/ft**4
    yhat=sum(rho*radius**4*pi**3*rpm[i]**2 for i in active)/(180000*lbf)
    assert q is not None and math.isclose(q,yhat,rel_tol=1e-11)
    count+=1
    f=[d[f'Fz{i+1}_H'] for i in active]
    if all(isinstance(x,D) for x in f):runs[a][-1]=(sum(map(abs,f)),yhat)
assert not p and len(runs)==47
scores={D(k):v for k,v in json.load(open('scores.json')).items()}
out=[]
for a,values in sorted(runs.items()):
    valid=[x for x in values if x]
    err=[q-y for y,q in valid]
    n=len(err)
    ae=sum(map(abs,err))
    den=sum(x[0] for x in valid)
    record=[len(values),n,ae,den,sum(err),sum(e*e for e in err)]
    assert all(math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-9) for x,y in zip(record,scores.pop(a)))
    out.append([int(a),len(values),n,float(ae/den) if den else None,float(ae/n) if n else None])
assert not scores
print('RESULT',count,'independent matches',json.dumps(out,separators=(',',':')))
Path('verified.json').write_text(json.dumps(out))
