"""Enumerate read-once arithmetic expressions. Development data is synthetic."""
from itertools import combinations,permutations
from fractions import Fraction as Q
from functools import lru_cache
import json
from pathlib import Path
import random

def compute(e,v):
    if isinstance(e,str):return v[e]
    op,l,r=e
    a,b=compute(l,v),compute(r,v)
    if op=='+':return a+b
    if op=='-':return a-b
    if op=='*':return a*b
    return a/b

def solve(names,rows,match):
    seen=0
    @lru_cache(None)
    def pool(keys):
        if len(keys)==1:return [keys]
        result=[]
        for n in range(1,len(keys)):
            for choice in combinations(keys,n):
                rest=''.join(c for c in keys if c not in choice)
                for a in pool(''.join(choice)):
                    for b in pool(rest):
                        for op in '+-*/':
                            if op in '+*' and choice[0]>rest[0]:continue
                            result.append([op,a,b])
        return result
    for n in range(1,len(names)+1):
        for ks in combinations(names,n):
            for e in pool(''.join(ks)):
                seen+=1
                try:
                    if all(match(compute(e,v),expected) for v,expected in rows):
                        return e,seen
                except ZeroDivisionError:pass
    raise ValueError('UNKNOWN')

def develop():
    rng=random.Random(113)
    # Learn an auxiliary program: retain exclusions, exclude the new key.
    rows=[]
    for _ in range(48):
        z,x=rng.sample(range(-5,6),2)
        b,d=rng.sample([2,-3,7,1,-1],2)
        for t,h,flag in [(x,d,True),(z,0,True),(z,b,False)]:
            rows.append((dict(x=Q(x),z=Q(t),b=Q(h),d=Q(d)),flag))
    gate,n=solve('bzxd',rows,lambda a,t:(a==0)==t)
    # Predict synthetic constants, straight lines and quadratics after 1..3 examples.
    rows=[]
    for _ in range(16):
        t,u,x,z=rng.sample(range(-6,7),4)
        for depth in [2,1,0]:
            coeff=[rng.randint(-7,7) for _ in range(depth+1)]
            def actual(a):return sum(Q(c)*Q(a)**i for i,c in enumerate(coeff))
            def prior(a):
                if not depth:return Q(0)
                if depth==1:return actual(t)
                return actual(t)+(actual(u)-actual(t))*(a-t)/(u-t)
            def mask(a):
                h=Q(1)
                for i,r in enumerate([t,u][:depth]):
                    d=Q(1) if i==0 else compute(gate,dict(z=Q(r),x=Q(t),d=Q(1),b=Q(1)))
                    h=compute(gate,dict(z=Q(a),x=Q(r),b=h,d=d))
                return h
            for a in (z,x,t):
                rows.append((dict(a=prior(a),b=mask(a),c=prior(x),d=mask(x),e=actual(x)),actual(a)))
    update,k=solve('abcde',rows,lambda p,t:p==t)
    print('tried',n,k,'learned',gate,update)
    return [update,gate]
if __name__=='__main__':
    Path('rules.json').write_text(json.dumps(develop()))
