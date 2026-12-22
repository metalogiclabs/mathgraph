"""Small closed interpreter. Data, exact arithmetic, quotation and substitution."""
import json,sys
from fractions import Fraction
from operator import add,sub,mul,truediv
ops={'+':add,'-':sub,'*':mul,'/':truediv}

def reduce(e,env):
    if isinstance(e,str):return env.get(e,e)
    if e[0]=='q':return e
    op,l,r=e
    a,b=reduce(l,env),reduce(r,env)
    if a[0]=='q' and b[0]=='q':
        return ['q',str(ops[op](Fraction(a[1]),Fraction(b[1])))]
    return [op,a,b]

def run(e,p,args):
    op,*xs=e
    if op=='get':return p[xs[0]]
    if op=='arg':return args[xs[0]]
    if op=='quote':return xs[0]
    if op=='list':return [run(x,p,args) for x in xs]
    if op=='bind':return reduce(run(xs[0],p,args),{k:run(v,p,args) for k,v in xs[1].items()})
    if op=='require':
        if run(xs[0],p,args)==['q','0']:raise ValueError('undefined')
        return run(xs[1],p,args)
    raise ValueError(op)
if __name__=='__main__':
    p,entry,batch=json.load(sys.stdin)
    print(json.dumps([run(p[entry],p,[['q',str(x)] for x in row]) for row in batch],separators=(',',':')))
