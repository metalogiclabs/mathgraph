"""Oracle independent of the sequential prefix algorithm and learner."""
from math import prod, factorial
import json
import hashlib
from pathlib import Path
from draw import select

def read(name):
    return json.loads(Path(name+'.json').read_text())

def truth(t,k,n):
    a,b,c,d = t
    def term(i):
        return prod(a*j+b for j in range(i))*prod(c*j+d for j in range(i))
    if k==0:
        return prod(a*j+b for j in range(n))
    if k==1:
        return term(n)
    if k==2:
        return sum(map(term,range(n+1)))
    m = n+12*a+b
    return d*factorial(2*m+c)//(factorial(m)*factorial(m+c))

def counts(out):
    good = sum(y==list(map(str,z)) for y,z in zip(out,labels,strict=True))
    return good,64-good-out.count(None),out.count(None)

def strings(rows):
    return [None if row is None else list(map(str,row)) for row in rows]

data = read('forecast')
assert data['seed']=='91379aa1ea0835d65e369aa1a4c0b4be4003f5a8'
assert hashlib.sha256(Path('forecast.json').read_bytes()).hexdigest()=='efbd5739d003d184ea4b0e109095d513ffdd3cbc8d4b2eab4e966cc197c69938'
assert hashlib.sha256(Path('reference.json').read_bytes()).hexdigest()=='8d70b0961b53f3d34e777b70bd7f64f2ed13eda82ab352b24d390a38611b032c'
rows = [[truth(t,k,n) for n in range(14)] for t in select(data['seed']) for k in range(4)]
assert data['rows']==[r[:10] for r in rows]
labels = [r[10:] for r in rows]
print('distinct tasks',len(set(map(tuple,rows))))
lines = ['import Replay','open Cold','set_option maxRecDepth 10000','set_option maxHeartbeats 4000000']
for mode,lineage in read('programs').items():
    for g,stage in enumerate(lineage,1):
        code = stage['code']
        guesses = data['predictions'][','.join(code)]
        print(mode,g,counts(strings(guesses)))
        if mode!='inherit':
            continue
        rules = str([[c=='Q' for c in w] for w in code]).lower()
        lines.append(f'def rules{g} : List (List Bool) := {rules}')
        for i,(xs,ys) in enumerate(zip(data['rows'],guesses,strict=True)):
            result = 'none' if ys is None else 'some '+str(ys)
            lines.append(f'theorem generation{g}_{i} : forecast rules{g} 4 {xs} = {result} := by decide +kernel')
for g,results in enumerate(read('reference'),1):
    print('original',g,counts(results))
Path('Blind.lean').write_text('\n'.join(lines)+'\n')
for g,stage in enumerate(read('programs')['inherit'],1):
    answers = data['predictions'][','.join(stage['code'])]
    print('distinct solved',g,len({tuple(r) for r,y in zip(rows,answers) if y==r[10:]}))
    for i,y in enumerate(answers):
        if y is not None:
            assert y == labels[i]
    assert answers.count(None)==64-16*g
