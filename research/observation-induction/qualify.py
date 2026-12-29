from trial import check, rng, seed, hashlib, json
from inquiry import identify

receipts=[]
def score(T,O):
    model,r=identify(T,O)
    result=check(T,O,model)
    assert result[0]=='exact'
    receipts.append([result,r,model])
for _ in range(128):
    n=rng.randrange(3,14)
    k=rng.randrange(2,6)
    aliases=list(range(k))+rng.choices(range(k),k=3)
    rng.shuffle(aliases)
    T=[[row[a] for a in aliases] for row in [rng.choices(range(n),k=k) for i in range(n)]]
    score(T,rng.choices(range(2),k=n))
print('inquiry random',len(receipts),'nonconstant',sum(t[0][2]>1 for t in receipts))
# Different generator: delayed resets and reversible cycles with distractors.
for length in range(4,36):
    for end in (0,length):
        T=[[min(i+1,length),0,i,(i-1)%(length+1),0] for i in range(length+1)]
        score(T,[int(i==end) for i in range(length+1)])
score([[min(i+1,7),0] for i in range(8)],[0]*7+[1])
print('inquiry total',len(receipts),'max corrections',max(t[1] for t in receipts))
print('inquiry digest',hashlib.sha256(json.dumps(receipts).encode()).hexdigest())
