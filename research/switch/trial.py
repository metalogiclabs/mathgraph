from pathlib import Path
import hashlib,json,sys
from discover import graph,proposals,classify

def read(dev):
    from lxml import etree
    graphs={}
    for line in Path('pins').read_text().splitlines():
        h,p=line.split()
        if (Path(p).stem=='fonts')!=dev:continue
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
        try:graphs[Path(p).stem]=graph(etree.DTD(p))
        except (ValueError,etree.DTDParseError) as e:graphs[Path(p).stem]=dict(UNKNOWN=str(e))
    return graphs
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='archive':graphs=json.load(open('graphs.json'))
    else:
        assert mode in ('dev','live')
        graphs=read(mode=='dev')
        Path('graphs.json').write_text(json.dumps(graphs,sort_keys=True))
    out={}
    for name,G in graphs.items():
        if 'UNKNOWN' in G:
            print(name,G)
            continue
        rows=[classify(G,*pair) for pair in proposals(G)]
        out[name]=rows
        print(name,len(G),'tags',len(set(r['core'][0] for r in rows)),'productive roots',
              {k:sum(r['family']==k for r in rows) for k in ('finite','counter','stack')})
    Path('predictions.json').write_text(json.dumps(out,sort_keys=True))
