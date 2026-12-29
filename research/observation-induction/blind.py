"""Membership-only challenge. No access to the checker during induction."""
from inquiry import induce
from trial import check, seed, json, hashlib, random

def blind(tokens, ask):
    # Same fixed suite for every machine of an alphabet size.
    r=random.Random(241)
    bank=[(a,)*n for a in tokens for n in range(1,49)]
    bank.extend(tuple(r.choices(tokens,k=r.randrange(1,49))) for _ in range(4096))
    samples=[(w,ask(w)) for w in bank]
    def challenge(model):
        codes,cols,out,_=model
        for w,y in samples:
            s=0
            for a in w:
                s=cols[codes[a]][s]
            if out[s]!=y:
                return w
    return induce(tokens,ask,challenge)

r=random.Random("blind"+seed)
receipts=[]
def score(T,O):
    def ask(w):
        s=0
        for a in w:
            s=T[s][a]
        return O[s]
    model,rounds=blind(tuple(range(len(T[0]))),ask)
    result=check(T,O,model)
    receipts.append([result,rounds,model])
def report(name,n):
    rows=receipts[-n:]
    print('blind',name,sum(x[0][0]=='exact' for x in rows),n,'nonconstant exact',
          sum(x[0][0]=='exact' and x[0][2]>1 for x in rows),
          'errors',[(i,x[0][1]) for i,x in enumerate(rows) if x[0][0]!='exact'])
for _ in range(128):
    n=r.randrange(3,14)
    k=r.randrange(2,6)
    aliases=list(range(k))+r.choices(range(k),k=3)
    r.shuffle(aliases)
    T=[[row[a] for a in aliases] for row in [r.choices(range(n),k=k) for i in range(n)]]
    score(T,r.choices(range(2),k=n))
report('random',128)
for n in range(4,36):
    for end in (0,n):
        score([[min(i+1,n),0,i,(i-1)%(n+1),0] for i in range(n+1)],[int(i==end) for i in range(n+1)])
report('cycles',64)
# A different family with rare, order-sensitive terminal events.
for n in range(3,19):
    word=r.choices(range(3),k=n)
    score([[i+1 if a==word[i] else 0 for a in range(3)] for i in range(n)]+[[0]*3],[0]*n+[1])
report('rare',16)
print('blind digest',hashlib.sha256(json.dumps(receipts).encode()).hexdigest())
