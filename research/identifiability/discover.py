"""Uniform reset-query identification, conditional on a declared context budget."""
from itertools import product

BUDGET=16

def index(law,n):
    m,p=law
    return n if n<m else m+(n-m)%p

def included(a,b):
    return a[0]<=b[0] and b[1]%a[1]==0

def fit(law,obs):
    values={}
    for n,v in obs.items():
        i=index(law,n)
        if values.setdefault(i,v)!=v:
            return None
    return values

def classify(obs,budget=BUDGET):
    if type(budget)!=int or not 1<=budget<=32:
        raise ValueError('budget outside supported range')
    if any(type(n)!=int or n<0 or type(v)!=bool for n,v in obs.items()):
        raise ValueError('expected nonnegative indices and Boolean answers')
    candidates={}
    for m in range(budget):
        for p in range(1,budget-m+1):
            values=fit((m,p),obs)
            if values is not None:
                candidates[m,p]=values
    if not candidates:
        return dict(status='UNKNOWN',reason='inconsistent with budget')
    maximal=[a for a in candidates if not any(a!=b and included(a,b) for b in candidates)]
    info=dict(budget=budget,compatible=len(candidates),weakest=maximal)
    for n in range(budget+budget*budget):
        votes={candidates[a].get(index(a,n)) for a in maximal}
        if None in votes or len(votes)>1:
            return dict(info,status='QUERY',index=n)
    rep=min(candidates,key=lambda a:(sum(a),a))
    return dict(info,status='CONDITIONAL',representative=rep,values=[candidates[rep][i] for i in range(sum(rep))])

def learn(ask,budget=BUDGET):
    obs={}
    while True:
        result=classify(obs,budget)
        if result['status']!='QUERY':
            return result,obs
        n=result['index']
        if n in obs:
            raise RuntimeError('repeated query')
        obs[n]=ask(n)

def predict(result,n):
    if result['status']!='CONDITIONAL':
        raise ValueError('no conditional identification')
    return result['values'][index(result['representative'],n)]

if __name__=='__main__':
    import json,sys
    data=json.load(sys.stdin)
    print(json.dumps(classify({int(k):v for k,v in data.items()})))
