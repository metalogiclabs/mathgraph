import json
import subprocess
from collections import Counter
from pathlib import Path
from itertools import product
from dataclasses import replace
from mathgraph_check.coherence import Source, Case, audit, ruling, synthesize, check
from oracle import resolve

assert __debug__
tables = []
def record(title, rows, expected):
    results = audit([r.name for r in rows], rows)
    print(title,dict(Counter(results.values())))
    assert Counter(results.values())==Counter(expected),results
    for kind in ('excess','missing','unknown'):
        if kind in results.values():
            print('WITNESS', next(k for k,v in results.items() if v==kind),kind)
    tables.append((title, rows, results))
    return results

# PKC negative probes are compiled separately. A malformed import or
# a parse error is a qualification failure, never a valid refusal.
intro=Path('pk/blueprint/PropertyKindCalculusBlueprint/Chapters/Introduction.lean').read_text()
src=Path('pk/PropertyKindCalculus/Quantity.lean').read_text()
assert 'Rule two: adding needs the same kind' in intro
assert 'of interval or ratio scale' in intro
assert 'def sub [Sub R] (_h : DifferenceKind k)' in src
pk='PKC 33faacef Introduction rules 1-2 and Quantity.sub'
kinds=['nominal','ordinal','interval','ratio']
for face in ['named','operator']:
    rows=[]
    for scale,op,same in product(kinds,['add','sub'],[True,False]):
        name=f'{face}/{scale}/{op}/' + ('same' if same else 'mixed')
        rhs='X' if same else 'Y'
        expr=('Quantity.'+op+' DifferenceKind.ofScale x y' if face=='named'
              else ('x + y' if op=='add' else 'x - y'))
        probe=f'''import PropertyKindCalculus.Quantity
open PropertyKindCalculus
def X : KindOfProperty := {{ id := "X", scale := .{scale} }}
def Y : KindOfProperty := {{ id := "Y", scale := .{scale} }}
def x : Quantity X Int := ⟨3⟩
def y : Quantity {rhs} Int := ⟨2⟩
def result : Quantity X Int := {expr}
'''
        Path('/tmp/Op.lean').write_text(probe)
        p=subprocess.run(['lean','/tmp/Op.lean'],cwd='pk',capture_output=True,text=True)
        if p.returncode:
            diag=p.stdout+p.stderr
            print(name,diag[:165])
            assert p.returncode==1 and 'Op.lean:7:' in diag
            assert any(w in diag.lower() for w in ['mismatch','synthesize','trivial','unsolved goals','default value','auto_param','failed to prove']),diag
        rule='required' if same and scale in ['interval','ratio'] else 'forbidden'
        rows.append(Case(name,(op,same,scale),p.returncode==0,(Source(pk,rule),)))
    record(face,rows,{'pass':16} if face=='named' else {'pass':12,'excess':4})
    coarse=[replace(r,key=r.key[:2]) for r in rows]
    status,pair=synthesize(coarse)
    assert status=='distinguish'
    print('SCALE OBLIGATION',pair)
    refined=[replace(r,key=r.key[:2]+(r.key[-1] in kinds[2:],)) for r in rows]
    state,gate=synthesize(refined)
    assert state=='gate'
    record(face+' proposed gate',[replace(r,actual=gate[r.key]) for r in refined],{'pass':16})
    if face=='named':
        omissions=[replace(r,actual=False) for r in rows]
        record('deletion control',omissions,{'pass':12,'missing':4})

# YAML: compare allowed outcome relations. This is distinct from whether
# an expression type-checks. Each wrong answer yields two discrepancies.
ysource='https://yaml.org/spec/1.2.2/#71-alias-nodes and section 3.2.2.2'
outputs=[s.split('|') for s in Path('/tmp/raw').read_text().splitlines() if s.startswith('[&')]
assert len(outputs)==36
rows=[]
for i,(doc,raw,out) in enumerate(outputs):
    if i%3==1: continue  # recursive strings need a graph contract
    assert out!='error' and raw!='error'
    want=resolve(doc,False)
    assert 'cycle' not in want
    for candidate in sorted({out,want}):
        name=doc+' => '+candidate
        rows.append(Case(name,(doc,candidate),out==candidate,
                   (Source(ysource,'required' if candidate==want else 'forbidden'),)))
record('yaml result relation',rows,{'pass':18,'excess':6,'missing':6})
# A graph-identity consumer of the two earlier cyclic examples.
orbit=Path('/tmp/orbit').read_text().splitlines()
targets={s.split('|')[0]:s.split('|')[2] for s in orbit if s.count('|')==2}
a,b='&a [[*a]]','[&a [*a]]'
assert targets[a]==targets[b]=='[[*a]]'
cyclic='https://yaml.org/spec/1.2.2/#3213-node-comparison'
q=Case('equal under unfolding vs topology',(a,b),True,(Source(cyclic,'open'),))
record('no policy',[q],{'unknown':1})
assert synthesize([q])[0]=='authority'
def policy(rule):
    return Source(cyclic,'open','synthetic test fixture',rule,'local cyclic equality choice')
record('test policy A',[replace(q,evidence=(policy('required'),))],{'pass':1})
record('test policy B',[replace(q,evidence=(policy('forbidden'),))],{'excess':1})
record('conflicting policies',[replace(q,evidence=(policy('required'),policy('forbidden')))],{'unknown':1})
identity=[Case('root again? '+s,targets[s],False,(Source(ysource,rule),))
          for s,rule in [(a,'required'),(b,'forbidden')]]
assert synthesize(identity)[0]=='distinguish'
print('IDENTITY',synthesize(identity))
assert synthesize([replace(r,key=(r.key,i)) for i,r in enumerate(identity)])[0]=='gate'

# Independent enumeration of every truth table on two keys for four rows.
count=0
for rules in product(['required','optional','forbidden','unresolved'],repeat=4):
    for keys in product(range(2),repeat=4):
        items=[Case(str(i),k,False,(Source('test',rule),))
               for i,(k,rule) in enumerate(zip(keys,rules))]
        solutions=[g for g in product([False,True],repeat=2)
                   if all(rule=='optional' or rule==('required' if g[k] else 'forbidden')
                          for k,rule in zip(keys,rules))]
        kind,data=synthesize(items)
        assert (kind=='gate')==bool(solutions)
        if solutions:
            assert all(data[k]==all(g[k] for g in solutions) for k in keys)
        elif 'unresolved' in rules: assert kind=='authority'
        else:
            i,j=map(int,data)
            assert keys[i]==keys[j] and {rules[i],rules[j]}=={'required','forbidden'}
        count+=1
print('EXHAUSTIVE',count)

# Emit closed data, never interpolated document text, into a Lean replay.
cert=['import Coherence','open Coherence','set_option maxRecDepth 10000','set_option maxHeartbeats 4000000']
report={}
def evidence(s):
    allowed=('required','optional','forbidden')
    rule=s.ruling if s.ruling in allowed else 'unresolved'
    choice=s.choice if s.choice in allowed else 'unresolved'
    return '⟨%s,.%s,%s,%s,.%s,%s⟩'%(json.dumps(s.clause.strip()),rule,
        str(s.ruling=='open').lower(),json.dumps(s.owner.strip()),choice,json.dumps(s.reason.strip()))
for i,(title,items,results) in enumerate(tables):
    keys={}
    rs=[]; fs=[]
    report[title]=[]
    for r in items:
        k=keys.setdefault(r.key,len(keys))
        cert.append(f'def evidence{i}_{len(rs)} : List Evidence := ['+','.join(map(evidence,r.evidence))+']')
        rs.append('⟨%d,settle evidence%d_%d,%s⟩'%(k,i,len(rs),str(r.actual).lower()))
        fs.append('.'+results[r.name])
        report[title].append([r.name,k,ruling(r),r.actual,results[r.name],[vars(s) for s in r.evidence]])
    cert.append(f'def rows{i} : List Row := ['+','.join(rs)+']')
    cert.append(f'theorem replay{i} : rows{i}.map check = ['+','.join(fs)+'] := by decide')
    cert.append(f'#print axioms replay{i}')
Path('Replay.lean').write_text('\n'.join(cert)+'\n')
Path('report.json').write_text(json.dumps(report,indent=2))
print('REPLAY',sum(map(len,report.values())),len(report))
