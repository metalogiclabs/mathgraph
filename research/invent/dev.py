from invent import induce,update
def obs(w):
    s=tuple(range(5))
    for a in w:
        s=tuple((x+1)%5 if a==0 else -x%5 for x in s)
    return s
m=induce(2,obs)
print(m)
assert m and not induce(2,obs,False)
import itertools
for w in itertools.product(range(2),repeat=8):
    s=[0]*len(m['ops'])
    for a in w:s=update(m,s,a)
    assert obs(w)==obs(sum((op*n for op,n in zip(m['ops'],s)),()))
