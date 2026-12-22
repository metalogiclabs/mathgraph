import json
from check import matrix
from invent import induce
from native import opaque
a=json.load(open('actions.json'))['fontTools']
m=json.load(open('models.json'))['fontTools']['learned']
lengths=[]
def ordinary(w):
    lengths.append(len(w))
    return matrix(a,w)
assert induce(2,opaque(ordinary))['laws']==m['laws']
depth=max(lengths)+1
def altered(w):
    return matrix(a,w) if w!=(0,)*depth else matrix(a,(1,))
assert induce(2,opaque(altered))['laws']==m['laws']
w=(0,)*depth
assert altered(w)!=ordinary(w)
print('delayed disagreement',depth,'proves sampled equality alone insufficient')
