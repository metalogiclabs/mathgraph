import xml.parsers.expat as expat
import re,json,hashlib,sys
from pathlib import Path
from native import words
from discover import predict

def extract(p):
    decl={}
    parser=expat.ParserCreate()
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_ALWAYS)
    parser=parser.ExternalEntityParserCreate(None)
    parser.ElementDeclHandler=decl.__setitem__
    parser.Parse(p.read_bytes(),True)
    def local(k):return k.split(':')[-1]
    names={k:chr(256+i) for i,k in enumerate(decl)}
    def regex(c):
        t,q,n,children=c
        if t==1:return ''
        if t==2:return '.*'
        if t==3:return '(?:'+'|'.join(map(regex,children))+')*'
        if t==4:r=names[n]
        else:r=('|' if t==5 else '').join(map(regex,children))
        return '(?:'+r+')'+['','?','*','+'][q]
    out={}
    for a,c in decl.items():
        r=re.compile(regex(c))
        out[local(a)]=[a.split(':')[0] if ':' in a else None,bool(r.fullmatch('')),
                      sorted(local(k) for k,v in names.items() if r.fullmatch(v))]
    return out

def instance(G,r,u,v):
    def tag(x):return (G[x][0]+':' if G[x][0] else '')+x
    L=[tag(a) for i in u for a in r['blocks'][i]]+list(map(tag,r['core']))
    R=list(map(tag,r['core'][::-1]))+[tag(a) for i in v for a in r['blocks'][i][::-1]]
    return L[0],''.join('<'+a+'>' for a in L)+''.join('</'+a+'>' for a in R)

def check(G,r,u,v):
    _,xml=instance(G,r,u,v)
    P=expat.ParserCreate()
    tags=[]
    P.StartElementHandler=lambda t,attrs:tags.append(t.split(':')[-1])
    try:P.Parse(xml,True)
    except expat.ExpatError:return False
    return G[tags[-1]][1] and all(b in G[a][2] for a,b in zip(tags,tags[1:]))

def cases(G,rows):
    for r in rows:
        blocks=r['blocks']
        assert len(set(map(tuple,blocks)))==len(blocks) and len(set(map(len,blocks)))==1
        assert check(G,r,(),())
        for i in range(len(blocks)):
            assert check(G,r,(i,),(i,))==r['start']
            for j in range(len(blocks)):
                assert check(G,r,(i,j),(j,i))==(r['loop'] and r['start'])
        for u,v in words(len(blocks)):
            expect=predict(r,u,v)
            assert check(G,r,u,v)==expect
            yield r,u,v,expect

if __name__=='__main__':
    graphs=json.load(open('graphs.json'))
    data=json.load(open('predictions.json'))
    for line in Path('pins').read_text().splitlines():
        h,file=line.split()
        p=Path(file)
        if p.stem not in data:continue
        g=graphs[p.stem]
        if sys.argv[1]=='live':
            assert hashlib.sha256(p.read_bytes()).hexdigest()==h
            other=extract(p)
            assert other==g,[(k,g[k],other.get(k)) for k in g if g[k]!=other.get(k)][:1]
        hist={}
        for r,u,v,b in cases(g,data[p.stem]):
            counts=hist.setdefault(r['family'],[0,0])
            counts[int(b)]+=1
        print(p.stem,hist,flush=True)
