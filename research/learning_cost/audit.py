"""Independent replay, without importing learner.py."""
import json,hashlib,itertools,ast
from pathlib import Path

def digest(x):
    return hashlib.sha256(json.dumps(x).encode()).hexdigest()

suite=ast.literal_eval(Path('Learn.lean').read_text().split('def plan : Suite := ')[1].splitlines()[0])
queries=[''.join('abc'[i] for i in w) for w in suite]
assert len(queries)==6 and sum(map(len,queries))==27
def expected(key,x):
    word=x.translate(str.maketrans('abc',key))
    return ''.join('1' if word.index(c)==i else '0' for i,c in enumerate(word))
def parse(path):
    lines=[x for x in Path(path).read_text().splitlines() if x.startswith(('commit ','prediction ','reveal '))]
    assert len(lines)==15
    got={}
    for j in range(5):
        c,p,r=lines[j*3:j*3+3]
        _,key,nonce,n=r.split()
        assert digest([key,nonce])==c.split()[1]
        assert int(n)==88566
        assert int(p.split()[2])==2**len(set(key))
        got[key]=p.split()[1]
        if path=='blind.log':
            data=json.loads(Path('trial%d.json'%j).read_text())
            assert list(data['training'])==queries
            assert all(expected(key,x)==y for x,y in data['training'].items())
    return got
a=parse('blind.log')
assert a==parse('symbolic.log')
assert set(a)=={'aaa','aab','aba','abb','abc'}
pool=[''.join(w) for i in range(1,11) for w in itertools.product('abc',repeat=i) if ''.join(w) not in queries]
assert len(pool)==88566
for key,d in sorted(a.items()):
    assert digest([expected(key,x) for x in pool])==d
    print(key,len(pool),'both native implementations match')
