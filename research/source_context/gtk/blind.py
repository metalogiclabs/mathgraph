from controls import run,paths
from pathlib import Path
import hashlib,json,secrets
manifest=json.loads(Path('manifest.json').read_text())
ids=[p for p in manifest if manifest[p]]
secrets.SystemRandom().shuffle(ids)
inputs=[dict(source=manifest[p]['source'],sha256=manifest[p]['sha256']) for p in ids]
a,b=[run(c,inputs) for c in paths()]
assert a==b and len(a)==len(ids)
out=dict(zip(ids,a))
for p in manifest:
    if p not in out:out[p]=dict(status='UNKNOWN',reason='no explicit rule')
Path('predictions.json').write_text(json.dumps(out,sort_keys=True))
print('prediction',hashlib.sha256(Path('predictions.json').read_bytes()).hexdigest())
