"""Independent bottom-up oracle, with breadth-first accounting of charged states."""
import json,sys,math
from collections import Counter
INF=math.inf
def score(task,p):
    rows=task['rows']
    n=len(rows)
    full=2**n-1
    price=task['price']
    sites=task['sites']
    count=2**(task['alphabet']-1)
    goal=task['target']
    base=[(sum(row[j]*2**i for i,row in enumerate(rows)),price) for j in task['base']]
    done=[False]*(full+1)
    for s in range(1,full+1):
        done[s]=len({goal[i] for i in range(n) if s>>i&1})==1
    def bottom(qs):
        levels={full}
        frontier={full}
        work=0
        while frontier:
            children=set()
            for s in frontier:
                if done[s]:continue
                work+=len(qs)
                for q,c in qs:
                    if s&q and s&~q:children.update([s&q,s&~q])
            frontier=children-levels
            levels.update(children)
        dp={}
        for s in sorted(levels):
            if done[s]:
                dp[s]=(0,s.bit_count())
                continue
            best=INF
            charge=0
            for q,c in qs:
                a,b=s&q,s&~q
                if not a or not b: continue
                cand=c+max(dp[a][0],dp[b][0])
                if cand<best:
                    best=cand
                    charge=s.bit_count()+dp[a][1]+dp[b][1]
            dp[s]=(best,charge)
        return (*dp[full],work)
    stock=bottom(base)[0]
    inv=verify=0
    languages={}
    for code in range(1,count):
        positive={i for i,bit in enumerate(reversed(bin(code)[2:])) if bit=='1'}
        qs=base+[(sum(2**i for i,r in enumerate(rows) if r[j] in positive),price+task['gate']) for j in sites]
        languages[code]=qs
        d,v,w=bottom(qs)
        inv+=n*len(sites)+w
        verify+=n*len(sites)+v
        assert p['candidates'][code-1]==[code,None if d==INF else d]
    live,code=min((INF if d is None else d,c) for c,d in p['candidates'])
    a=task['runs']*stock
    b=inv+verify+task['runs']*live
    expected=dict(invention=inv,verification=verify,stock=stock,live=live,code=code,cold=a,warm=b,best=min(a,b))
    for k,x in expected.items():
        assert p[k]==(None if x==INF else x),(k,p[k],x)
    if live==INF:return 'impossible'
    for i,y in enumerate(goal):
        node=p['tree']
        budget=live
        while 'yes' in node:
            assert (node['m'],node['c']) in languages[code]
            budget-=node['c']
            node=node['yes' if node['m']>>i&1 else 'no']
        assert node['answer']==y and budget>=0
    return 'gain' if b<a else 'tie' if a==b else 'loss'

tasks=json.load(open(sys.argv[1]))
pred=json.load(open(sys.argv[2]))
assert len(tasks)==len(pred)
if len(tasks)==1:
    print('RESULT calibration',score(tasks[0],pred[0]))
else:
    assert len(tasks)==160
    for k,label in enumerate(['groups','registers','graphs','loss','teams']):
        part=slice(k*32,(k+1)*32)
        outcomes=Counter(score(t,p) for t,p in zip(tasks[part],pred[part]))
        print('BATCH',label,dict(outcomes))
        if label=='teams':
            strict=sum(p['candidates'][10][1]<p['stock'] for p in pred[part])
            best=sum(p['candidates'][10][1]==p['live'] for p in pred[part])
            print('RESULT frozen rule execution strict / optimal',strict,best)
    print('RESULT matched 160')
