import hashlib,json,subprocess,sys
from pathlib import Path
import xml.etree.ElementTree as ET

def pin(p):
    return dict(pattern=p,sha256=hashlib.sha256(p.encode()).hexdigest())

def collect(dev):
    sources={}
    for line in Path('pins').read_text().splitlines():
        h,path=line.split()
        name=Path(path).name
        if (name=='freedesktop.org.xml')!=dev:
            continue
        raw=Path(path).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==h
        pats=list(dict.fromkeys(e.attrib['pattern'] for e in ET.fromstring(raw).findall('.//{*}glob')))
        sources[name]=pats[:12] if dev else pats
    return sources

def execute(inputs):
    outputs=[]
    for cmd in [['mathgraph-frontier'],['sh','../../plugins/devin/scripts/frontier.sh']]:
        outputs.append(json.loads(subprocess.check_output(cmd,input=json.dumps(inputs),text=True)))
    assert outputs[0]==outputs[1] and len(outputs[0])==len(inputs)
    return outputs[0]

def generate(rows):
    lines=['import Stop','open Frontier','set_option maxHeartbeats 16000000','set_option maxRecDepth 8192']
    for i,r in enumerate(rows):
        if r['status']=='UNKNOWN':continue
        words=[[r['masks'][ord(c)-1] for c in w] for w in r['access']]
        lines.extend([f'def a{i} : List Nat := {r["alphabet"]}',f'def w{i} : List Word := {words}',
                 f'theorem complete{i} : cert {r["stars"]} a{i} w{i} = true := by decide +kernel'])
    Path('Instances.lean').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('dev','live','archive')
    bad=execute([{},dict(pin('a'),pattern='b'),pin('[z-a]'),pin('é'),pin('*a'+'?'*12),pin('**a?b*'),pin('')])
    assert [r['status'] for r in bad]==['UNKNOWN']*5+['CANDIDATE']*2
    sources=collect(mode=='dev') if mode!='archive' else json.loads(Path('sources.json').read_text())
    keys=sorted(set().union(*sources.values()))
    out=execute(list(map(pin,keys)))
    results=dict(zip(keys,out))
    for filename,obj in [('sources.json',sources),('predictions.json',results)]:
        if mode=='archive':
            assert json.loads(Path(filename).read_text())==obj
        else:
            Path(filename).write_text(json.dumps(obj,sort_keys=True))
    generate(out)
    print({k:len(v) for k,v in sources.items()},'unique',len(keys),'unknown',sum(r['status']=='UNKNOWN' for r in out))
