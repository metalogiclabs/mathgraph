"""Exact membership learning on three symbols with seen-set context."""
from itertools import permutations

ABC="abc"
def trace(word):
    mask=0
    for c in word:
        j=ABC.index(c)
        yield 3*mask+j
        mask |= 1<<j

def design():
    # Every path that reaches two distinct symbols uses exactly one ordered pair.
    used=set()
    result=[]
    for i,(a,b,c) in enumerate(permutations(ABC)):
        word=''
        for letter in (a+b+c if frozenset((a,b)) not in used else a+b):
            word+=letter
            mask=frozenset(word)
            if mask not in used:
                word+=''.join(sorted(mask))
                used.add(mask)
        result.append(word)
    assert set().union(*(set(trace(w)) for w in result))==set(range(24))
    assert sum(map(len,result))==27
    return result

def learn(oracle):
    table=[None]*24
    for w in design():
        y=oracle(w)
        if len(y)!=len(w) or any(type(b)!=bool for b in y):
            raise ValueError("need one Boolean per symbol")
        for e,b in zip(trace(w),y):
            if table[e] not in (None,b):raise ValueError("inconsistent context")
            table[e]=b
    return table

def predict(table,w):
    return [table[e] for e in trace(w)]

def quotient(table):
    # Infer the smallest behavioral state graph from the identified function.
    labels=[0]*8
    while True:
        ids={}
        rows=[tuple((table[3*q+i],labels[q|(1<<i)]) for i in range(3)) for q in range(8)]
        new=[ids.setdefault(r,len(ids)) for r in rows]
        if new==labels:
            return [rows[labels.index(j)] for j in range(len(ids))]
        labels=new

if __name__=='__main__':
    print(design())
