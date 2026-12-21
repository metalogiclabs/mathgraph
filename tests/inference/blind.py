import hashlib,itertools,json,os,subprocess,sys,secrets
from pathlib import Path
from lxml import etree as xml

def words(a,l,h):
    return [''.join(p) for n in range(l,h+1) for p in itertools.product(a,repeat=n)]

def run(table):
    routes=[['mathgraph-infer'],['sh','plugins/devin/scripts/infer.sh']]
    answers=[]
    for cmd in routes:
        got=subprocess.check_output(cmd,input=json.dumps(table).encode())
        r=json.loads(got)
        assert r['authority']=='advisory' and r['status']=='CANDIDATE'
        answers.append(r['model'])
    assert answers[0]==answers[1]
    return answers[0]

def interpret(m,x):
    q=0
    y=m['initial']
    for c in x:
        q,s=m['states'][q]['step'][c]
        y+=s
    return y+m['states'][q]['final']

def digest(x):
    return hashlib.sha256(json.dumps(x).encode()).hexdigest()

if __name__=='__main__':
    print(xml.LIBXML_VERSION,flush=True)
    old=json.loads(Path('source.json').read_text())
    source=run(old)
    Path('source_model.json').write_text(json.dumps(source))
    assert all(interpret(source,x)==y for x,y in old.items())
    modes=['string($x)','normalize-space($x)']
    secrets.SystemRandom().shuffle(modes)
    root=xml.Element('root')
    for mode in modes:
        salt=secrets.token_hex()
        print('commit',digest([mode,salt]),flush=True)
        oracle=xml.XPath(mode)
        for a,h in [(' a',12),(' aB\t',7)]:
            train={x:str(oracle(root,x=x)) for x in words(a,0,5)}
            model=run(train)
            pool=words(a,6,h)
            pred=[interpret(model,x) for x in pool]
            print(len(a),len(train),len(model['states']),digest(model),digest(pred),flush=True)
            truth=[str(oracle(root,x=x)) for x in pool]
            print('correct',sum(u==v for u,v in zip(pred,truth)),len(pool),flush=True)
            assert pred==truth
            if mode.startswith('normalize') and len(a)==2:
                Path('target_model.json').write_text(json.dumps(model))
                Path('target.json').write_text(json.dumps(train))
        print('reveal',mode,salt,flush=True)
