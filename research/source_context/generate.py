import json
from pathlib import Path
manifest=json.load(open('mapping.json'))
results=json.load(open('predictions.json'))
out='import Coverage\n'+Path('Instances.lean').read_text()
for sha,name in manifest.items():
    records=[r for r in results.values() if r.get('sha256')==sha]
    xs=records[0]['representatives']
    assert all(r['representatives']==xs for r in records)
    assert all(type(x)==int and x>=0 for x in xs)
    out+=f"""
theorem {name}_suite : Language.determines {name} {xs} :=
  Coverage.complete _ _ (by decide +kernel)
#print axioms {name}_suite
"""
Path('Suites.lean').write_text(out)
