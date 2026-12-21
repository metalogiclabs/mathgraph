from native import sources,readers,evaluate,opaque
from invent import induce
import json,sys
from pathlib import Path
if sys.argv[1]=='live':sources()
else:assert sys.argv[1]=='replay'
out={}
for name,mul in readers().items():
    ops=json.load(open('actions.json'))[name]
    oracle=evaluate(mul,ops)
    baseline=induce(len(ops),opaque(oracle),False)
    m=induce(len(ops),opaque(oracle))
    print(name,'raw',bool(baseline),'learned',m and (m['ops'],len(m['laws']),m['queries']))
    out[name]={'raw':baseline,'learned':m}
Path('models.json').write_text(json.dumps(out,sort_keys=True))
