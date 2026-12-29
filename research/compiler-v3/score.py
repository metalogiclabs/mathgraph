from statistics import median,geometric_mean
import sys,json,math
from pathlib import Path
c=sys.argv[1]
cost=sum(int(Path(i+'.ns').read_text()) for i in ('proof',c))
data={}
for line in Path(c+'.log').read_text().splitlines():
    i,n,t,k,x=map(int,line.split())
    if t:data.setdefault((i,n,k),[]).append(x/16384)
assert len(data)==600 and all(len(v)==12 for v in data.values())
print('stats',c,'charge_s',cost/1e9)
for modes in [(128,),(4096,),(128,4096)]:
    times=[[sum(median(data[i,n,k]) for n in modes)/len(modes) for i in range(100)] for k in range(3)]
    for k in (0,1):
        a,b=times[k],times[2]
        ratios=[x/y for x,y in zip(a,b)]
        d=sum(a)-sum(b)
        print('stats',c,modes,'vs',('native','direct')[k],'wins',sum(x>1 for x in ratios),'geo',round(geometric_mean(ratios),5),'total',round(sum(a)/sum(b),5),'ns',round(sum(a),2),round(sum(b),2),'break_even',math.ceil(cost/d) if d>0 else 'never','net_1M_1B',*[round(sum(a)*r/(sum(b)*r+cost),5) for r in (10**6,10**9)])
    if len(modes)==2:Path(c+'.json').write_text(json.dumps(times))
