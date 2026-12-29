"""Workload definitions are separate from the optimizer."""
import json,random,sys,secrets
from pathlib import Path
class V:
    def __init__(self,*node):
        self.i=len(nodes)
        nodes.append(node)
    def __add__(self,v):return V('+',self.i,v.i)
    def __mul__(self,v):return V('*',self.i,v.i)
    def __sub__(self,v):return V('-',self.i,v.i)
def start(n):
    global nodes,width
    width=n
    nodes=[]
    return [V('x',i) for i in range(n)]
def total(xs):
    r=xs[0]
    for x in xs[1:]:r=r+x
    return r
def end(name,*ys):
    jobs[name]=dict(inputs=width,nodes=nodes,roots=[y.i for y in ys])
def window(xs,n):
    return [total(xs[i:i+n]) for i in range(len(xs)-n+1)]
jobs={}
x=start(33)
end('box_delta',total(x[1:])-total(x[:-1]))
x=start(17)
end('tent_delta',total(window(x[1:],8))-total(window(x[:-1],8)))
x=start(16)
end('haar_energy',total([(a+b)*(a+b)+(a-b)*(a-b) for a,b in zip(x[::2],x[1::2])]))
x=start(8)
end('dispersion',total([(a-b)*(a-b) for i,a in enumerate(x) for b in x[i+1:]]))
x=start(6)
t=x[-1]
p=x[:-1]
while len(p)>1:p=[a+t*(b-a) for a,b in zip(p,p[1:])]
end('bezier',p[0])
a,b,c,d,e,f,u,v=start(8)
a,b,c,d,e,f=a+u,b+v,c+u,d+v,e+u,f+v
end('oriented_area',a*d+c*f+e*b-b*c-d*e-f*a)
x=start(16)
end('dot',total([a*b for a,b in zip(x[:8],x[8:])]))
x=start(12)
p=x[0]
for y in x[1:]:p=p*x[0]+y
end('horner',p)
# Hidden coefficient and topology draws. No changes to the compiler after the seed.
seed=sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
print('seed',seed)
Path('seed').write_text(seed)
rng=random.Random(seed)
for j in range(12):
    n=rng.randrange(4,10)
    x=start(n+1)
    z=x.pop()
    rng.shuffle(x)
    if j%3==0:
        out=total([(a-z)*(a-z) for a in x])-V('k',n)*z*z
    elif j%3==1:
        # Adjacent weighted filters, with repetitions but no guarantee of cancellation.
        w=[V('k',rng.randrange(1,5)) for _ in x]
        out=total([a*b for a,b in zip(x,w)])-total([a*b for a,b in zip(x[1:]+[z],w)])
    else:
        out=total([(a+z)*(b+z) for a,b in zip(x,x[1:])])
    end('draw'+str(j),out)
Path('jobs.json').write_text(json.dumps(jobs))
