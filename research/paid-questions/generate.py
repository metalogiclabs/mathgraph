"""Generate unseen finite tasks only after the frozen source checks pass."""
import json, random, sys
rng = random.Random(int(sys.argv[1],16))

def tasks():
    for family in ['groups','registers','graphs','loss','teams']:
        for trial in range(32):
            n=rng.randint(5,9)
            if family=='teams':
                size=5+trial%3
                vectors=[rng.choices(range(3),k=size) for _ in range(n)]
                pairs=[(i,j) for j in range(size) for i in range(j)]
                triples=rng.sample([(i,j,k) for i in range(size) for j in range(size)
                                    for k in range(j) if i!=j and i!=k],10)
                def pattern(a,b,c):
                    if a==b==c: return 3
                    if a==b: return 0
                    if a==c: return 1
                    if b==c: return 2
                    return 4
                base=[[int(v[i]==v[j]) for i,j in pairs] for v in vectors]
                rows=[b+[pattern(v[i],v[j],v[k]) for i,j,k in triples] for v,b in zip(vectors,base)]
                m=len(pairs)
                yield dict(rows=rows,base=list(range(m)),sites=list(range(m,m+10)),
                           target=list(map(str,base)),alphabet=5,price=10,gate=1,runs=100000)
                continue
            if family=='groups':
                # Distinct strings can encode the same team partition.
                words=rng.sample(range(3**4),n)
                values=[[x//3**j%3 for j in range(4)] for x in words]
                pairs=[(i,j) for j in range(4) for i in range(j)]
                base=[[int(v[i]==v[j]) for i,j in pairs] for v in values]
                goal=[str(b) for b in base]
            elif family=='registers':
                words=rng.sample(range(32),n)
                base=[[(x>>i)&1 for i in range(5)] for x in words]
                goal=[(x.bit_count()%2 if trial%2 else x%7) for x in words]
            elif family=='graphs':
                edges=[(i,j) for j in range(4) for i in range(j)]
                base=[[(x>>i)&1 for i in range(6)] for x in rng.sample(range(64),n)]
                goal=[]
                for bits in base:
                    seen={0}
                    for _ in range(3):
                        for active,(i,j) in zip(bits,edges):
                            if active and (i in seen or j in seen):
                                seen.update([i,j])
                    goal.append(len(seen) if trial%2 else int(3 in seen))
            else:
                base=[[rng.randrange(2) for _ in range(4)] for _ in range(n)]
                base[-1]=base[0][:]
                goal=list(range(n))
            m=len(base[0])
            sites=rng.sample([(i,j) for i in range(m) for j in range(i)],rng.randint(2,6))
            rows=[b+[2*b[i]+b[j] for i,j in sites] for b in base]
            yield dict(rows=rows,base=list(range(m)),sites=list(range(m,m+len(sites))),
                       target=goal,alphabet=4,price=rng.randint(4,16),
                       gate=[0,1,3,25][trial%4],runs=[1,100000][trial//4%2])
json.dump(list(tasks()),sys.stdout)
