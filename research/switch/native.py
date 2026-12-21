import json,hashlib,sys,itertools,random
from pathlib import Path
from lxml import etree as E
from discover import predict

def words(n):
    small=[w for k in range(4) for w in itertools.product(range(n),repeat=k)]
    tests=set(itertools.product(small,repeat=2))
    rng=random.Random(20261222)
    for d in (4,8,16,32):
        u=tuple(rng.randrange(n) for _ in range(d))
        v=u[::-1]
        tests.update([(u,v),(u,v[1:]),(u[1:],v)])
        if n==2:
            tests.add((u,(1-v[0],)+v[1:]))
            tests.add((u,u))
    return sorted(tests)

def native(dtd,G,r,u,v):
    def tag(a):return (G[a][0]+':' if G[a][0] else '')+a
    left=[a for i in u for a in r['blocks'][i]]+r['core']
    right=r['core'][::-1]+[a for i in v for a in reversed(r['blocks'][i])]
    ns=sorted({G[a][0] for a in left+right if G[a][0] and G[a][0]!='xml'})
    decl=''.join(f' xmlns:{x}="urn:trial:{x}"' for x in ns)
    s=''.join('<'+tag(a)+(decl if i==0 else '')+'>' for i,a in enumerate(left))
    s+=''.join('</'+tag(a)+'>' for a in right)
    try:doc=E.fromstring(s.encode())
    except E.XMLSyntaxError as e:
        if e.error_log.last_error.type_name in ('ERR_TAG_NAME_MISMATCH','ERR_TAG_NOT_FINISHED','ERR_DOCUMENT_END'):return False
        raise
    if dtd.validate(doc):return True
    errors={e.type_name for e in dtd.error_log}
    ignore={'DTD_MISSING_ATTRIBUTE','DTD_UNKNOWN_ATTRIBUTE','DTD_ATTRIBUTE_DEFAULT','DTD_ATTRIBUTE_VALUE','DTD_ATTRIBUTE_REDEFINED'}
    content={'DTD_NOT_PCDATA','DTD_CONTENT_MODEL','DTD_NOT_EMPTY','DTD_INVALID_CHILD','DTD_UNKNOWN_ELEM','DTD_NOT_STANDALONE','DTD_CONTENT_ERROR'}
    if not errors or errors-ignore-content:raise ValueError(errors)
    return not bool(errors-ignore)

def main():
    files={Path(p).stem:(h,p) for h,p in (s.split() for s in Path('pins').read_text().splitlines())}
    graphs=json.load(open('graphs.json'))
    stats={}
    for name,rows in json.load(open('predictions.json')).items():
        h,p=files[name]
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
        dtd=E.DTD(p)
        tally=[0,0,0,0]
        for r in rows:
            for u,v in words(len(r['blocks'])):
                try:got=native(dtd,graphs[name],r,u,v)
                except (ValueError,E.XMLSyntaxError) as e:
                    if not tally[3]:print('exception',r,str(e)[:200])
                    tally[3]+=1
                    continue
                want=predict(r,u,v)
                if got!=want:
                    if not tally[2]:print('difference',r,u,v,got,want)
                    tally[2]+=1
                else:tally[int(got)]+=1
        print(name,tally,flush=True)
        stats[name]=tally
    Path('native.json').write_text(json.dumps(stats,sort_keys=True))
    assert all(not (a[2] or a[3]) for a in stats.values())
if __name__=='__main__':main()
