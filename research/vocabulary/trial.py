import json,sys,hashlib,subprocess,itertools
from pathlib import Path
from pin import inventory
work={'toml':([sys.executable,'native.py'],'1'),'js':(['node','native.js'],'1.2.3'),'cpp':(['./native'],'1'),'perl':(['perl','native.pl'],'1')}
A=''.join(map(chr,range(32,127)))
def native(name,pairs):
    cmd,stem=work[name]
    raw=''.join(stem+a+b+'\n' for a,b in pairs)
    v=subprocess.check_output(cmd,input=raw,text=True)
    assert len(v)==len(pairs) and set(v)<=set('01')
    return v
def run(cmd,data,code=0):
    r=subprocess.run(cmd,input=json.dumps(data),text=True,capture_output=True)
    assert r.returncode==code,r.stderr
    return json.loads(r.stdout)
def test(name,live):
    path=Path(name+'.json')
    if live:
        assert inventory()==json.loads(Path('pins.json').read_text())
        raw=native(name,list(itertools.product(A,repeat=2)))
        rows=[raw[i:i+95] for i in range(0,len(raw),95)]
    else:
        old=json.loads(path.read_text())
        rows=old['rows']
    data=dict(rows=rows,sha256=hashlib.sha256('\n'.join(rows).encode()).hexdigest())
    out=[]
    for cmd in [['mathgraph-vocabulary'],['sh','../../plugins/devin/scripts/vocabulary.sh']]:
        for bad in [{},dict(data,sha256='bad'),dict(data,rows=['1','00']),dict(data,rows=['x'])]:
            assert run(cmd,bad,2)['status']=='UNKNOWN'
        out.append(run(cmd,data))
    assert out[0]==out[1]
    result=out[0]
    cols=result['columns']
    def signature(r,js):return ''.join(r[j] for j in js)
    def separates(js):return len({signature(r,js) for r in states})==len(states)
    states=set(rows)
    # Independent enumeration, reducing only byte-identical columns.
    unique=list(dict(zip(zip(*rows),range(95))).values())
    minimum=next(k for k in range(len(unique)+1) if any(separates(s) for s in itertools.combinations(unique,k)))
    assert minimum==len(cols) and separates(cols)
    lost={}
    for j in cols:
        rest=[x for x in cols if x!=j]
        lost[A[j]]=next([A[i],A[h]] for i,h in itertools.combinations(range(95),2) if rows[i]!=rows[h] and signature(rows[i],rest)==signature(rows[h],rest))
    if live:
        obs=native(name,[(a,A[j]) for a in A for j in cols])
        reconstructed=''.join(result['decode'][obs[i*minimum:(i+1)*minimum]] for i in range(95))
        reverse=native(name,list(itertools.product(A,repeat=2))[::-1])
        assert reconstructed==raw==reverse[::-1]
        path.write_text(json.dumps(dict(data,result=result,ablation=lost,reverse_sha256=hashlib.sha256(reverse.encode()).hexdigest()),sort_keys=True))
    else:
        assert result==old['result'] and lost==old['ablation']
        assert hashlib.sha256(''.join(rows)[::-1].encode()).hexdigest()==old['reverse_sha256']
    print(name,len(states),minimum,repr(signature(A,cols)),len(unique),flush=True)
    values=[int(r[::-1],2) for r in rows]
    mask=sum(1<<i for i in cols)
    return f'def {name}Rows : List Nat := {values}\ntheorem {name}Ok : adequate {name}Rows {mask} := (exact _ _).mp (by decide +kernel)\n#print axioms {name}Ok\n'
mode=sys.argv[1]
assert mode in ['dev','live','archive']
proof='import Vocabulary\nopen Vocab\nset_option maxHeartbeats 12000000\nset_option maxRecDepth 8000\n'
for n in (['toml'] if mode=='dev' else work):
    proof+=test(n,mode!='archive')
Path('Results.lean').write_text(proof)
