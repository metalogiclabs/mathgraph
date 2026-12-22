import json
from pathlib import Path
lines=['import Direct','open Direct']
for name in ['path','text']:
    model=json.load(open(name+'.json'))
    emissions=set()
    for t in model['updates']:
        emissions.add(t['initial'])
        for r in t['rules']:
            emissions.add(r['end'])
            emissions.update(s for s,q in r['next'].values())
    tokens=[list(map(ord,v)) for v in sorted(emissions)]
    lines.extend([f'def {name}L : List (List Nat) := {tokens}',
                  f'theorem {name}No (tr : List (List Nat)) (h : ∀ c ∈ tr, c ∈ {name}L) : ¬ object tr.flatten := noObject {name}L (by decide +kernel) tr h',
                  f'#print axioms {name}No'])
Path('Literals.lean').write_text('\n'.join(lines)+'\n')
