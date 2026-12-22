from learn import learn,words
from vm import execute
def f(w):return w.replace('2','')
m=learn(3,map(f,words(3,6)))
assert m and all(execute(m,w)==f(w) for w in words(3,8))
print(m)
