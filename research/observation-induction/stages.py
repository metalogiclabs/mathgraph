"""MathGraph paid menus. Units are input prices, not CPU time."""
import json,sys
from functools import cache
from itertools import combinations
from discover import compress

def stages(job):
    rows,loss,setup,price,uses=(job[k] for k in ('rows','loss','setup','price','uses'))
    root=tuple(range(len(rows)))
    ids=[compress(x[j] for x in rows) for j in range(len(price))]
    @cache
    def finish(s):
        return min((max(loss[i][a] for i in s),a) for a in range(len(loss[0])))
    @cache
    def split(s,j):
        cells={}
        for i in s:
            cells.setdefault(ids[j][i],[]).append(i)
        return tuple(map(tuple,cells.values()))
    # Same independent threshold queries as audit.mjs, metered online.
    memo={}
    def can(s,mask,b):
        if b<0:return False
        key=(s,mask,b)
        if key in memo:return memo[key]
        ok=any(all(loss[i][a]<=b for i in s) for a in range(len(loss[0])))
        for j,c in enumerate(price):
            if ok:break
            if mask>>j&1 and c<=b:
                groups=split(s,j)
                if len(groups)>1:
                    ok=all(can(t,mask^(1<<j),b-c) for t in groups)
        memo[key]=ok
        return ok
    results=[]
    work=0
    yield finish(root)[0]*uses,0
    for k in range(len(price)+1):
        for menu in combinations(range(len(price)),k):
            @cache
            def solve(s):
                nonlocal work
                work+=1
                val,a=finish(s)
                tree=['stop',a]
                for j in menu:
                    work+=1
                    parts=split(s,j)
                    if len(parts)<2: continue
                    children=[solve(t) for t in parts]
                    charge=price[j]+max(x[0] for x in children)
                    if charge<val:
                        val=charge
                        tree=['ask',j,[[rows[t[0]][j],x[1]] for t,x in zip(parts,children)]]
                return val,tree
            run,tree=solve(root)
            mask=sum(1<<i for i in menu)
            assert can(root,mask,run) and not can(root,mask,run-1)
            upfront=sum(setup[j] for j in menu)
            results.append((upfront+uses*run,k,menu,run,tree))
        if k:
            yield min(results)[0],work+len(memo)
