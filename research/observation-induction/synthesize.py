"""MathGraph. No access to the generator, telemetry layout, or long target."""
from itertools import combinations
from discover import compress

def learn(rows, actions, ask):
    # Compute the first backwards reachable set from one-step terminal experiments.
    y=[]
    cost=0
    for j in range(len(rows)):
        for a in actions:
            cost+=1
            if ask(j,a):
                y.append(True)
                break
        else:
            y.append(False)
    if len(set(y))<2:
        return None,cost
    # Minimum projection separating incompatible futures.
    n=len(rows[0])
    for k in range(n+1):
        for cols in combinations(range(n),k):
            keys=[tuple(x[c] for c in cols) for x in rows]
            if compress(keys)!=compress(zip(keys,y)):
                continue
            m=dict(zip(keys,y))
            if len(m)!=2**k:
                continue
            return (cols,m),cost
    return None,cost

def solve(rule, actions, ask, limit=1024):
    # At run time acquire only selected fields. Fan out if several branches survive.
    if rule is None:
        return None,0
    cols,m=rule
    queue=[()]
    cost=0
    for p in queue:
        for a in actions:
            if cost==limit:
                return None,cost
            w=p+(a,)
            hit,x=ask(w,cols)
            cost+=1
            if hit:
                return w,cost
            if m[x]:
                queue.append(w)
    return None,cost
