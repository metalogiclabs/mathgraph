"""Emit only whitelisted Lean syntax and numeral atoms from the extracted tree."""
from pathlib import Path
import json

def nat(x):
    assert type(x)==int and x>=0
    return str(x)

def expr(t):
    k,a,*rest=t
    if k in ('lt','lit','mod','equal'):
        tag={'lt':'lessThan','lit':'lit','mod':'residue','equal':'equal'}[k]
        return f'(.{tag} {nat(a-1 if k=="mod" else a)})'
    ops={'if':'fun x y z => if x = 0 then z else y','!':'fun x _ _ => if x = 0 then 1 else 0',
         '&&':'fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1',
         '||':'fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1'}
    for name,s in [('==','='),('!=','≠'),('<','<'),('>','>'),('<=','≤'),('>=','≥')]:
        ops[name]=f'fun x y _ => if x {s} y then 1 else 0'
    args=[expr(u) for u in t[1:]]
    return '(.node ('+ops[k]+') '+' '.join(args+['(.lit 0)']*(3-len(args)))+')'

out="""import Source
open Source
set_option maxRecDepth 16000
set_option maxHeartbeats 12000000
"""
seen={}
for r in json.load(open('predictions.json')).values():
    if r['status']!='CANDIDATE' or r['sha256'] in seen:continue
    name='r'+str(len(seen))
    seen[r['sha256']]=name
    table='['+','.join(map(nat,r['outputs']))+']'
    m,p=nat(r['cutoff']),nat(r['period'])
    out+=f"""
def {name} : Expr := {expr(r['tree'])}
theorem {name}_check : cut {name} = {m} ∧ cycle {name} = {p} ∧
    (List.range ({m}+{p})).map (value {name}) = {table} := by decide +kernel
#print axioms {name}_check
"""
Path('Instances.lean').write_text(out)
Path('mapping.json').write_text(json.dumps(seen,indent=2))
