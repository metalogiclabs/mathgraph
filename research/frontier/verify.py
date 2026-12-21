"""Independent parser, product traversal and two native readers."""
import ctypes,fnmatch,hashlib,json,locale,random,re
from pathlib import Path
locale.setlocale(locale.LC_ALL,'C')
lib=ctypes.CDLL(None).fnmatch
lib.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int]
abc=''.join(chr(i) for i in range(1,128))
def verify(p,r):
    assert hashlib.sha256(p.encode()).hexdigest()==r['sha256']
    tokens=re.findall(r'\[[^\]]+\]|.',p,re.S)
    assert ''.join(tokens)==p
    def epsilon(S):
        S=set(S)
        for i,t in enumerate(tokens):
            if i in S and t=='*':S.add(i+1)
        return frozenset(S)
    def model(q,c):
        x=(q&r['stars'])|((q&r['masks'][ord(c)-1])<<1)
        return x|((x&r['stars'])<<1)
    start=1+2*(r['stars']%2)
    def run(w):
        q=start
        for c in w:q=model(q,c)
        return q
    assert sorted(set(r['masks']))==sorted(r['alphabet']) and len(r['masks'])==127
    assert [run(w) for w in r['access']]==r['states']
    assert [bool(q&r['end']) for q in r['states']]==r['answers']
    cols={}
    for c in abc:
        matches=tuple(i for i,t in enumerate(tokens) if t!='*' and fnmatch.fnmatchcase(c,t))
        cols[(matches,r['masks'][ord(c)-1])]=c
    stars={i for i,t in enumerate(tokens) if t=='*'}
    todo=[(epsilon({0}),start)]
    seen=set(todo)
    for S,q in todo:
        assert (len(tokens) in S)==bool(q&r['end'])
        for (M,_),c in cols.items():
            pair=(epsilon((stars&S)|{i+1 for i in M if i in S}),model(q,c))
            if pair not in seen:
                seen.add(pair)
                todo.append(pair)
    assert {q for S,q in seen}==set(r['states'])
    rng=random.Random(20261222)
    words=set(r['access'])
    samples={''.join(rng.choices(abc,k=rng.randrange(1,80))) for _ in range(64)}
    samples.update('x'*4096+w for w in r['access'])
    samples.update(w+'x'*4096 for w in r['access'])
    samples-=words
    for w in words|samples:
        got=lib(p.encode(),w.encode(),0)
        assert got in (0,1) and (got==0)==fnmatch.fnmatchcase(w,p)==bool(run(w)&r['end']),(p,repr(w)[:80])
    return [len(words),len(samples),len(cols),max(map(len,words)),len(seen)]

if __name__=='__main__':
    data=json.loads(Path('predictions.json').read_text())
    results={p:verify(p,r) for p,r in data.items() if r['status']=='CANDIDATE'}
    assert results
    Path('audit.json').write_text(json.dumps(results,sort_keys=True))
    print('verified',len(results),'access',sum(x[0] for x in results.values()),'unqueried samples',sum(x[1] for x in results.values()),'max depth',max(x[3] for x in results.values()),'products',sum(x[4] for x in results.values()))
