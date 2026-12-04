"""Frozen independent finite oracle. The package under test supplies actual values only."""
import argparse
import itertools
import json
import random
import sys
from pathlib import Path

def cases():
    rng=random.Random(891742063)
    for i in range(24):
        n=[0,1,2,3,4,7,11,5,8,12,1,6][i%12]
        vals=[rng.choice([-3,-1,0,0,0,1,3]) for _ in range(n)]
        if i in (4,7,13,18,21):vals=[0]*n
        yield {"vals":vals,"k":1+(i*3)%5,"d":i%5,"width":1+(i%4),"nth":(i*7)%13,
               "one_shot":i%3!=0,"revcols":i%2==0,"choose":[j for j in range(n) if rng.randrange(3)==0]}

def expected(api,s):
    v=s["vals"];k=s["k"];n=len(v)
    if api=="unzip":return [[x+31*j for x in v] for j in range(s["width"])] if v else []
    if api=="adjacent":return [[any(x==0 for x in v[max(0,i-s["d"]):i+s["d"]+1]),y] for i,y in enumerate(v)]
    if api=="locate":return [i for i in range(n-k+1) if sum(v[i:i+k])==0]
    if api=="replace":
        out=[];i=0
        while i<n:
            if i+k<=n and v[i:i+k]==[0]*k:out.extend([47,48]);i+=k
            else:out.append(v[i]);i+=1
        return out
    if api=="nth_or_last":return v[min(s["nth"],n-1)] if v else 65537
    if api=="combination_index":return list(itertools.combinations(range(n),len(s["choose"]))).index(tuple(s["choose"]))
    if api=="powerset":return [list(t) for r in range(min(4,n)+1) for t in itertools.combinations(v[:4],r)]
    raise ValueError(api)

def adjudicate(root,study):
    sys.path.insert(0,str(study.resolve()))
    sys.path.insert(0,str(root.resolve()))
    import more_itertools as m
    from inventory import APIS,sample
    assert Path(m.__file__).resolve().is_relative_to(root.resolve())
    results=[]
    for i,s in enumerate(cases()):
        diffs={}
        for a in APIS:
            actual=sample(m,a,s);target={"value":expected(a,s)}
            if actual!=target:diffs[a]={"expected":target,"actual":actual}
        results.append({"case":i,"matched":not diffs,"differences":diffs})
    return {"scenarios":len(results),"operations":len(results)*len(APIS),"passed":sum(r["matched"] for r in results),"cases":results}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("study",type=Path)
    print(json.dumps(adjudicate(**vars(p.parse_args())),sort_keys=True))
