import json
from pathlib import Path
from check import matrix
models=json.load(open('revised.json'))
actions=json.load(open('actions.json'))
def lit(a):return '⟨'+','.join(map(str,a))+'⟩'
def arr(xs):return '['+','.join(map(lit,xs))+']'
text=['import Invent','open Invent','set_option maxHeartbeats 16000000','set_option maxRecDepth 8000']
for name,r in models.items():
    m=r['learned']
    ops=actions[name]
    values=[matrix(ops,w) for w in m['ops']]
    text += [f'def {name} (i : Fin {len(values)}) : Op := {arr(values)}.getD i.val identityOp']
    for i,w in enumerate(m['ops']):
        text.append(f'theorem {name}Op{i} : {name} {i} = compileOps {arr([ops[a] for a in w])} := by decide +kernel')
    for b,a,c,d in m['laws']:
        text.append(f'theorem {name}Rule{b}_{a} : ({c} : Nat) < {b} ∧ mul ({name} {b}) ({name} {a}) = mul ({name} {c}) ({name} {d}) := by decide +kernel')
    text.extend([f'theorem {name}Closed : closed {name} := by decide +kernel',
        f'theorem {name}All (w : Word {len(values)}) : ∃ v, ordered v ∧ v.length = w.length ∧ ∀ p, eval {name} w p = eval {name} v p := normal _ {name}Closed w',
        f'#print axioms {name}All'])
Path('Rules.lean').write_text('\n'.join(text)+'\n')
