from verify import verify
from copy import deepcopy
import json
from pathlib import Path
data=json.loads(Path('predictions.json').read_text())
for p,r in data.items():
    for name in ['answer','edge','frontier','pin']:
        x=deepcopy(r)
        if name=='answer':x['answers'][0]=not x['answers'][0]
        if name=='edge':x['masks']=[0]*127
        if name=='pin':x['sha256']=''
        if name=='frontier':
            for k in ('access','states','answers'):x[k].pop()
        try:verify(p,x)
        except AssertionError:continue
        raise ValueError((p,name))
print(4*len(data),'corruptions rejected')
