"""MathGraph paid menus. Units are input prices, not CPU time."""
import json,sys
from functools import cache
from itertools import combinations
from discover import compress

def optimize(job):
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
    results=[]
    work=0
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
            upfront=sum(setup[j] for j in menu)
            results.append((upfront+uses*run,k,menu,run,tree))
    total,_,menu,run,tree=min(results)
    return dict(total=total,menu=menu,run=run,tree=tree,planUnits=work,
                menuValues=[(x[2],x[3]) for x in results])

if __name__=='__main__':
    json.dump([optimize(j) for j in json.load(sys.stdin)],sys.stdout,separators=(',',':'))
