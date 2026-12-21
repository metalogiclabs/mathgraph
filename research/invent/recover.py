from expand import extend
from native import readers,evaluate,opaque
import json
from pathlib import Path
d=json.load(open('models.json'))
for k,x in d.items():
    if x['learned'] is not None:continue
    raw=json.load(open('actions.json'))[k]
    x['learned']=extend(len(raw),opaque(evaluate(readers()[k],raw)))
    print(k,x)
Path('revised.json').write_text(json.dumps(d,sort_keys=True))
