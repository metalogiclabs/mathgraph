"""Fixed-order paid decision tree, terminal alternatives and exact residual sharing."""
from decimal import Decimal as D
from pathlib import Path
from collections import defaultdict
import json
R=[10**6,10**8,10**9,10**10]
def bits(h,arm,clang,haar):
    return (h//2,int(arm),int(clang),int(haar),h%2)
def archive():
    rows=[]
    for line in Path('../compiler-v4/RESULTS.md').read_text().splitlines():
        if line.startswith('Model name:'):arm='Neoverse' in line
        if not line.startswith('stats '):continue
        w=line.split()
        if w[3]=='all':continue
        direct=D(w[w.index('direct_s')+1])
        if w[2]=='1000000':rows.append(direct)
    assert len(rows)==16
    out=[]
    for line in Path('../compiler-v4/RESULTS.md').read_text().splitlines():
        if line.startswith('Model name:'):arm='Neoverse' in line
        if not line.startswith('stats '):continue
        w=line.split()
        if w[2]!='10000000000' or w[3]=='all':continue
        # At 10B every V4 graph tried both schedules. Remove common build by differencing.
        ns=(D(w[w.index('direct_s')+1])-rows.pop(0))*10**9/(10**10-10**6)
        ratio=D(w[w.index('run')+1])
        fee=D(w[w.index('incremental_s')+1])*10**9
        haar=w[3]=='haar'
        for h,r in enumerate(R):
            out.append((bits(h,arm,w[1]=='clang++',haar),75 if haar else 25,
                        round(ns*r),round(ns*r/ratio+fee)))
    assert len(out)==64 and len(set(x[0] for x in out))==32
    return out

def fit():
    nodes=[]
    def intern(t):
        if t not in nodes:nodes.append(t)
        return nodes.index(t)
    def visit(rows,i):
        d=sum(x[2] for x in rows)
        f=sum(x[3] for x in rows)
        best=min(d,f)
        g=int(f<d)
        if i==5:return best,g,f'(.last {d} {f})'
        fee=1000*sum(x[1] for x in rows)
        l,a,u=visit([x for x in rows if not x[0][i]],i+1)
        r,b,v=visit([x for x in rows if x[0][i]],i+1)
        if fee+l+r<best:best,g=fee+l+r,(i,a,b)
        return best,g,f'(.node {d} {f} {i} {fee} {u} {v})'
    rows=archive()
    val,g,tree=visit(rows,0)
    def compact(p):
        if type(p)==int:return intern([p]),1
        i,l,r=p
        a,x=compact(l)
        b,y=compact(r)
        return intern([i,a,b]),1+x+y
    root,size=compact(g)
    Path('policy.json').write_text(json.dumps(dict(nodes=nodes,root=root,cases=rows)))
    code=['import Gate','open V5','set_option maxHeartbeats 8000000','def m : Menu := '+tree]
    for j,n in enumerate(nodes):
        t=f'.done {str(bool(n[0])).lower()}' if len(n)==1 else f'.ask {n[0]} g{n[1]} g{n[2]}'
        code.append(f'def g{j} : Gate := '+t)
    code+=['example : ['+','.join('g'+str(j) for j in range(len(nodes)))+'].Nodup := by decide +kernel','def deployed := g'+str(root),'example : legal m deployed := by simp [legal,m,deployed,'+','.join('g'+str(j) for j in range(len(nodes)))+']',
           f'example : price m deployed = {val} := by decide +kernel',
           'theorem minimum : ∀ q, legal m q → price m deployed ≤ price m q := optimal m deployed (by decide +kernel)',
           '#print axioms minimum']
    Path('Fit.lean').write_text('\n'.join(code)+'\n')
    print('fit',val,'direct',sum(r[2] for r in rows),'full',sum(r[3] for r in rows),'tree',size,'dag',len(nodes),nodes)

if __name__=='__main__':fit()
