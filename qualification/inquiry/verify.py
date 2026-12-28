"""Independent replay of the sealed tables. No import of the generator."""
import itertools as it
import json, os, subprocess
from pathlib import Path
import numpy as np
import spiceypy as spice
import yaml

assert __debug__
def load(n):
    return json.loads(Path(n+'.json').read_text())

def lean(root, file, rows):
    p=subprocess.run(['lean','--run',file],cwd=root,input='\n'.join(rows)+'\n',
        text=True,capture_output=True,env={**os.environ,'LEAN_PATH':str(Path(root).resolve())})
    if p.returncode: raise RuntimeError(p.stdout[:1000]+p.stderr[:500])
    return p.stdout.splitlines()

cert=['import Inquiry','open Inquiry','set_option maxRecDepth 10000',
      'set_option maxHeartbeats 5000000']
def check(name,d,rows):
    assert d['answers']==rows and len(set(map(tuple,rows)))==len(rows)
    f=d['fine']
    assert d['questions']==load('questions')[name]
    n=len(f['basis'])
    assert n==f['classes']
    # Independently test every subset of the canonical menu.
    columns=[b['columns'][0] for b in f['basis']]
    words=[sum(int(r[j]!=rows[0][j])<<i for i,j in enumerate(columns)) for r in rows]
    assert f['codes']==words
    for j in range(len(rows[0])):
        values=[r[j] for r in rows]
        if len(set(values))>1:
            assert any(all((r[j]!=r[c])==(rows[0][j]!=rows[0][c]) for r in rows) for c in columns)
    for mask in range(1<<n):
        assert (len({v&mask for v in words})==len(rows))==(mask==(1<<n)-1)
    for j,b in enumerate(f['basis']):
        a,c=b['pair']
        assert words[a]^words[c]==1<<j
    # Sort in descending order so powers near the top are also replayed.
    cert.append(f'def {name}Rows : List Nat := '+str(sorted(words)))
    cert.append(f'theorem {name}Basis (keep : Fin {n} → Prop) : '
                f'Decides (occurs {n} {name}Rows) id (fun i v => v i) keep ↔ ∀ i, keep i := by\n'
                f'  apply exact_basis <;> decide')
    cert.append(f'#print axioms {name}Basis')
    print("PASS",name,len(rows),"models",n,"questions",1<<n,"subsets")

p=load('pkc')
# Generate the proper signed permutation matrices independently.
matrices=set()
for perm in it.permutations(range(3)):
    for signs in it.product([-1,1],repeat=3):
        m=np.eye(3,dtype=int)[list(perm)]*np.array(signs)[:,None]
        if round(np.linalg.det(m))==1: matrices.add(tuple(m.flatten().tolist()))
assert set(map(tuple,p['inputs']))==matrices and len(p['inputs'])==24
candidates=list(it.chain.from_iterable(p['options']))
entries=[json.loads(x) for x in lean('pk','.github/repair/Probe.lean',
         [' '.join(map(str,q)) for q in candidates]) if x.startswith('[')]
assert len(entries)==len(candidates)
lookup=dict(zip(map(tuple,candidates),entries))
assert spice.tkvrsn("TOOLKIT")=='CSPICE_N0067'
signs=[]
for m,options in zip(p['inputs'],p['options']):
    r=np.array(m,dtype=float).reshape(3,3)
    qs=spice.m2q(r)
    assert qs[0]>=0
    matches=[]
    for q in options:
        row=lookup[tuple(q)]
        den=sum(x*x for x in q)
        assert row[4:]==[v*den for v in m]
        v=np.array(row[:4])/np.sqrt(den)
        assert v[0]>=0 and np.max(abs(spice.q2m(v)-r))<1e-14
        matches.append(np.max(abs(v-qs))<1e-14)
    # The two unit representatives are antipodal. Only a zero scalar retains both.
    assert len(options)==1+int(qs[0]==0) and sum(matches)==1
    signs.append(options[matches.index(True)])
assert signs in p['worlds']
assert list(map(list,it.product(*p['options'])))==p['worlds']
print('PASS PKC and CSPICE',len(entries),'representatives',len(matrices),'matrices')
check('pkc',p,[[lookup[tuple(w[i])][j]>0 for i,j in p['menu']] for w in p['worlds']])

y=load('yaml')
# Restricted growth strings enumerate partitions independently of relation filtering.
def partitions(prefix):
    if len(prefix)==4: yield prefix; return
    for k in range(max(prefix,default=-1)+2):
        yield from partitions(prefix+[k])
relations={tuple(z[i]==z[j] for i,j in y['menu']) for z in partitions([])}
assert set(map(tuple,y['worlds']))==relations
check('yaml',y,y['worlds'])
def key(n,a): return '&'+a+' '+'['*n+'*'+a+']'*n
def keyshape(n,a): return a+'['*n+'*'+a+']'*n
def period(root):
    seen=[]; node=root
    while node not in seen:
        assert isinstance(node,yaml.SequenceNode) and len(node.value)==1
        seen.append(node)
        node=node.value[0]
    assert node is root
    return len(seen)
docs={}
for a,b in [('a','b'),('u','v')]:
    for i,j in y['menu']:
        l,r=i+1,j+1
        s=f'? {key(l,a)}/: 0/? {key(r,b)}/: 1'
        docs[s]=keyshape(l,a)+';'+keyshape(r,b)
        root=yaml.compose(s.replace('/','\n'),Loader=yaml.CLoader)
        assert [period(k) for k,_ in root.value]==[l,r]
native=[s.split('|') for s in lean('yy','Keys.lean',docs) if s.startswith('? ')]
assert len(native)==len(docs) and all(docs[s]==raw for s,raw,_ in native)
assert all(q['question'].removeprefix('Duplicate keys? ').replace(' / ','/') in docs for q in y['questions'])
print('PASS YAML native key shapes and independently composed graphs',len(native))
Path('Replay.lean').write_text('\n'.join(cert)+'\n')
