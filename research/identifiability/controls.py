from discover import *
# Exhaustive independent truth-table expansion for smaller budgets.
for b in range(1,6):
    laws=[(m,p) for m in range(b) for p in range(1,b-m+1)]
    universe=set()
    for m,p in laws:
        for bits in product((False,True),repeat=m+p):
            universe.add((bits[:m]+bits[m:]*40)[:32])
    cases=0
    for labels in product((False,True,None),repeat=7):
        obs={i:v for i,v in enumerate(labels) if v is not None}
        possible=[t for t in universe if all(t[i]==v for i,v in obs.items())]
        r=classify(obs,b)
        if not possible:assert r['status']=='UNKNOWN'
        elif len(possible)==1:
            assert r['status']=='CONDITIONAL'
            assert tuple(predict(r,i) for i in range(32))==possible[0]
        else:
            assert r['status']=='QUERY' and len({t[r['index']] for t in possible})==2
        cases+=1
    print('budget',b,'tested',cases)
# A nonperiodic-looking sample can be explicitly incompatible.
assert classify({i:i==16 for i in range(17)})['status']=='UNKNOWN'
# An over-budget rule can mimic an in-budget one until after stopping.
r,obs=learn(lambda i:i%17==0)
assert r['status']=='CONDITIONAL' and 17 not in obs and not predict(r,17)
print('budget violation: observed 0..16, next unseen disagreement at 17')
