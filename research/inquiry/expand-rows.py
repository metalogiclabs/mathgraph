"""Rebuild every partition over all words and check local minima."""
import json,subprocess,sys,copy
from pathlib import Path
read=lambda f:[json.loads(x) for x in Path(f).read_text().splitlines()]
from domains import adapter
from itertools import product
plans=read('plans')
data=json.load(open('public.json'))
games=[];answers=[];edits=[]
for d,P in zip(data,plans,strict=True):
    readout,goal=adapter(d)
    B=P['beliefs']
    ids={tuple(s):i for i,s in enumerate(B)}
    g=[]
    words=[''.join(x) for n in range(1,P.get('depth',4)+1) for x in product('01',repeat=n)]
    for S in B:
        terminal=len(set(map(goal,S)))==1
        qs=[]
        if not terminal:
            # Keep even non-informative probes as self loops. Retain
            # duplicate outcomes at their distinct costs.
            for p in words:
                if d['domain']=='math' and int('1'+p,2)%d['prime']==d['target']:continue
                if d['domain']=='software' and p==d['target']:continue
                groups={}
                for w in S:groups.setdefault(readout(w,p),[]).append(w)
                qs.append([len(p),[ids[tuple(C)] for C in groups.values()]])
        g.append([terminal,qs])
    base=d['base']
    costs=[(w^base).bit_count() for w in range(32) if goal(w)!=goal(base) and all(readout(w,p)==readout(base,p) for p in '01')]
    v=P['conflict']
    edits.append((costs,0 if v is None else 1+(v^base).bit_count()))
    games.append(g);answers.append(P['solution'])
with open('Rows.lean','w') as out:
    print("""import Std
set_option maxRecDepth 10000
set_option maxHeartbeats 8000000
-- 0 is infinity, n+1 represents n
def takeBest (a b : Nat) := if a == 0 then b else if b == 0 then a else min a b
def query (c : Nat) (xs : List Nat) : Nat :=
  if xs.contains 0 then 0 else c + xs.foldl max 0
def row (goal : Bool) (qs : List Nat) (v : Nat) : Bool :=
  (if goal then 1 else qs.foldl takeBest 0) == v
""",file=out)
    # Nearest edit and minimum useful probe costs. Beyond the initial
    # menu retain only the least price for each identical child set.
    rows=[f'row false {[1+c for c in cs]} {v}' for cs,v in edits]
    for g,a in zip(games,answers,strict=True):
        v=lambda t:0 if a[t] is None else a[t][0]+1
        for j,(ok,qs) in enumerate(g):
            partitions={}
            for price,ch in qs:
                target=tuple(sorted(ch))
                partitions[target]=min(price,partitions.get(target,price))
            qs=[(price,list(target)) for target,price in partitions.items()]
            terms=','.join(f'query {c} {[v(t) for t in ts]}' for c,ts in qs)
            rows.append('row '+('true' if ok else 'false')+' ['+terms+'] '+str(v(j)))
    for start in range(0,len(rows),8):
        print('example : ['+',\n'.join(rows[start:start+8])+'].all id = true := by decide +kernel',file=out)
    print(f'#eval "RESULT checked {len(rows)} rows"',file=out)

