import re,hashlib,json,sys
from pathlib import Path
from learn import learn
from oracle import compare,compile_ref

def tasks(mode):
    if mode=='dev':return [('toy',re.compile('(ab|ba)*c{1,3}')),('late',re.compile('a{17}b'))]
    if mode=='archive':
        return [(tag,re.compile(p,f)) for tag,p,f in json.loads(Path('inputs.json').read_text())]
    assert mode=='live'
    import yaml
    assert hashlib.sha256(Path(yaml.resolver.__file__).read_bytes()).hexdigest()=='f4bf9561f9b89961f1503d558385fbae30d12bfed565de9bf76c33abb63620a6'
    d={}
    for entries in yaml.SafeLoader.yaml_implicit_resolvers.values():
        for label,rx in entries:d.setdefault((rx.pattern,rx.flags),label.split(':')[-1])
    Path('inputs.json').write_text(json.dumps([(tag,p,f) for (p,f),tag in d.items()]))
    return [(tag,re.compile(p,f)) for (p,f),tag in d.items()]

def trial(rx):
    ref,syms,groups=compile_ref(rx)
    model,access,tests,errors,cache=learn(syms,lambda w:rx.fullmatch(w)!=None,lambda m:compare(ref,m,syms)[0])
    word,rel=compare(ref,model,syms)
    assert word is None and len(set(i for i,j in rel))==len(ref)
    return dict(model=model,ref=ref,groups=groups,access=access,tests=tests,errors=errors,queries=cache,relation=rel)
if __name__=='__main__':
    results=[]
    for tag,rx in tasks(sys.argv[1]):
        try:
            d=trial(rx)
            print(tag,len(d['ref']),len(d['model']),len(d['queries']),len(d['errors']),len(d['groups']))
        except (KeyError,ValueError) as e:
            d=dict(unknown=str(e))
            print(tag,d)
        results.append((tag,d))
    Path('models.json').write_text(json.dumps(results,sort_keys=True))
