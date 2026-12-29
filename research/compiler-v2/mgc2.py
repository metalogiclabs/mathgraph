"""MathGraph V2: symbolic translation validation for straight-line UInt64 graphs."""
import json,sys,re,time,math
from pathlib import Path
from collections import Counter
MOD=1<<64
LIMIT=2048

class Graph:
    def __init__(self):
        self.nodes=[]
        self.ids={}
    def make(self,op,a,b=None):
        node=(op,a) if b is None else (op,a,b)
        if node not in self.ids:
            self.ids[node]=len(self.nodes)
            self.nodes.append(node)
        return self.ids[node]
    def trim(self,roots):
        live=set(roots)
        for i in reversed(range(len(self.nodes))):
            if i in live and len(self.nodes[i])==3:live.update(self.nodes[i][1:])
        g=Graph()
        rename={}
        for i in sorted(live):
            op,*args=self.nodes[i]
            rename[i]=g.make(op,*([rename[x] for x in args] if len(args)==2 else args))
        return g,[rename[i] for i in roots]
    def cost(self):
        return sum(3 if op=='*' else 1 if op in ('+','-') else 0 for op,*_ in self.nodes)

def read(doc):
    n=doc['inputs']
    assert type(n)==int and 1<=n<=256
    g=Graph()
    idx=[]
    for op,*args in doc['nodes']:
        if not all(type(i)==int for i in args):raise ValueError('integer operands required')
        if op in ('k','x') and len(args)==1 and 0<=args[0]<(n if op=='x' else MOD):
            idx.append(g.make(op,*args))
        elif op in ('+','-','*') and len(args)==2 and all(0<=x<len(idx) for x in args):
            idx.append(g.make(op,idx[args[0]],idx[args[1]]))
        else:raise ValueError('invalid or forward edge')
    if not doc['roots'] or any(type(x)!=int or not 0<=x<len(idx) for x in doc['roots']):
        raise ValueError('invalid roots')
    return g.trim([idx[x] for x in doc['roots']])

class Budget(Exception):pass
def normal(g):
    # Keys are sorted products of input indices; no input values are sampled.
    forms=[]
    for op,i,*rest in g.nodes:
        if op=='x':p={(i,):1}
        elif op=='k':p={():i} if i else {}
        else:
            a,b=forms[i],forms[rest[0]]
            if op=='*':
                if len(a)*len(b)>LIMIT*4:raise Budget
                p={}
                for u,c in a.items():
                    for v,d in b.items():
                        if len(u)+len(v)>32:raise Budget
                        m=tuple(sorted(u+v))
                        p[m]=(p.get(m,0)+c*d)%MOD
            else:
                p=a.copy()
                for m,c in b.items():
                    p[m]=(p.get(m,0)+(c if op=='+' else -c))%MOD
            p={m:c for m,c in p.items() if c}
            if len(p)>LIMIT:raise Budget
        forms.append(p)
    return forms

def emit(forms,mode):
    g=Graph()
    def product(i,j):
        if g.nodes[i]==('k',1):return j
        if g.nodes[j]==('k',1):return i
        return g.make('*',min(i,j),max(i,j))
    def build(poly):
        if not poly:return g.make('k',0)
        if len(poly)>1:
            common=math.gcd(*(min(v,MOD-v) for v in poly.values()))
            if common>1:
                divided={m:((v if v<=MOD//2 else v-MOD)//common)%MOD for m,v in poly.items()}
                return product(g.make('k',common),build(divided))
        if mode=='square' and all(len(m)==2 for m in poly):
            # Try a rank-one square plus a diagonal correction.
            xs=sorted({x for mon in poly for x in mon})
            if len(xs)>1:
                cross={poly.get((i,j),0) for i in xs for j in xs if i<j}
                if len(cross)==1:
                    c=cross.pop()
                    c=c if c<=MOD//2 else c-MOD
                    if c and c%2==0:
                        a=c//2
                        diag={(i,i):(poly.get((i,i),0)-a)%MOD for i in xs}
                        u=build({(i,):1 for i in xs})
                        v=product(g.make('k',abs(a)),product(u,u))
                        return g.make('-' if a<0 else '+',build({m:k for m,k in diag.items() if k}),v)
        freq=Counter(x for m in poly for x in set(m))
        if freq and mode!='flat':
            x={'square':min(freq),'high':max(freq),'low':min(freq),'common':max(freq,key=lambda i:(freq[i],-i))}[mode]
            if freq[x]>1:
                a,b={},{}
                for m,c in poly.items():
                    if x in m:
                        k=m.index(x)
                        a[m[:k]+m[k+1:]]=c
                    else:b[m]=c
                v=product(g.make('x',x),build(a))
                return g.make('+',v,build(b)) if b else v
        s=None
        for m,c in sorted(poly.items(),key=lambda z:z[1]>MOD//2):
            neg=c>MOD//2
            t=g.make('k',MOD-c if neg else c)
            for i in m:t=product(t,g.make('x',i))
            if s is None and not neg:s=t
            else:s=g.make('-' if neg else '+',g.make('k',0) if s is None else s,t)
        return s
    return g.trim([build(p) for p in forms])

def optimize(g,roots):
    best=(g,roots,'source')
    try:
        allforms=normal(g)
        goals=[allforms[i] for i in roots]
        for mode in ('flat','common','low','high','square'):
            q,ends=emit(goals,mode)
            if q.cost()<best[0].cost():
                chk=normal(q)
                assert goals==[chk[i] for i in ends]
                best=q,ends,mode
    except (Budget,RecursionError):
        return g,roots,'budget_fallback'
    return best
def code(name,g,roots):
    lines=[f'static inline void {name}(const uint64_t *x, uint64_t *y) {{']
    for j,(op,i,*rest) in enumerate(g.nodes):
        e=f'x[{i}]' if op=='x' else f'UINT64_C({i})' if op=='k' else f'v{i} {op} v{rest[0]}'
        lines.append(f'  const uint64_t v{j} = {e};')
    for j,r in enumerate(roots):lines.append(f'  y[{j}] = v{r};')
    return '\n'.join(lines+['}'])

def term(g,r):
    g,(r,)=g.trim([r])
    parts=[]
    for j,(op,i,*rest) in enumerate(g.nodes):
        e=f'x {i}' if op=='x' else str(i) if op=='k' else f'v{i} {op} v{rest[0]}'
        parts.append(f'let v{j} : UInt64 := {e};')
    return '('+' '.join(parts)+f' v{r})'

def compile_graph(name,doc):
    if not re.fullmatch('[a-z][a-z0-9_]*',name):raise ValueError(name)
    g,r=read(doc)
    t=time.perf_counter_ns()
    q,s,m=optimize(g,r)
    dt=time.perf_counter_ns()-t
    print('plan',name,m,g.cost(),q.cost(),len(g.nodes),len(q.nodes),'ns',dt)
    header=code('ref_'+name,g,r)+'\n'+code('mg_'+name,q,s)
    proof=''
    for j,(a,b) in enumerate(zip(r,s,strict=True)):
        ident=f'eq_{name}_{j}'
        proof+=f'theorem {ident} (x : Nat → UInt64) :\n  {term(g,a)} =\n  {term(q,b)} := by grind\n#print axioms {ident}\n'
    return header,proof,dict(inputs=doc['inputs'],nodes=q.nodes,roots=s,method=m)

if __name__=='__main__':
    docs=json.loads(Path(sys.argv[1]).read_text())
    if not docs:raise ValueError('empty package')
    h='#pragma once\n#include <stdint.h>\n'
    p='import Std\nset_option maxHeartbeats 8000000\nset_option maxRecDepth 8000\n'
    plans={}
    for name,doc in docs.items():
        c,l,plans[name]=compile_graph(name,doc)
        h+=c+'\n'
        p+=l
    Path('graphs.h').write_text(h)
    Path('Proof.lean').write_text(p)
    Path('plans.json').write_text(json.dumps(plans))
