import csv,json,random,sys,hashlib,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
import numpy as np
seed=sys.argv[1]
rng=random.Random(seed)
# Use V3's original pinned coefficient extraction, stopping before the V3 draw.
source=Path('../compiler-v3/extract.py').read_text()
exec(source.split('seed=sys.argv')[0])
old={(int(r['width']),int(r['outputs'])) for r in csv.DictReader(open('../compiler-v3/local-medians.csv'))}
assert len(old)==100
old.update(random.Random('ce2f6e369c1afbd4').sample(sorted(set(pool)-old),25))
assert len(old)==125
jobs=[['av1',n,m,graph(n,m)[1]] for n,m in rng.sample(sorted(set(pool)-old),25)]
def get(path,sha):
    url='https://raw.githubusercontent.com/opencv/opencv/4.11.0/'+path
    b=subprocess.check_output(['curl','--retry','4','-fsSL',url])
    assert hashlib.sha1(('blob %d'%len(b)).encode()+bytes([0])+b).hexdigest()==sha
    return b
for model,sha in [('profileface','486d8e3d83075578c446be96b75a2414efe75ecb'),('fullbody','3ef752cb6c1f4fcc5cc37c5777f412d01e04edbc'),('upperbody','3c75aa6927762b1a54a104c9926cd0a8d4891e17')]:
    root=ET.fromstring(get('data/haarcascades/haarcascade_'+model+'.xml',sha))
    features=[]
    for f in root.find('cascade/features'):
        if int(f.findtext('tilted','0')):continue
        rect=[]
        for r in f.find('rects'):
            x,y,w,h,c=map(float,r.text.split())
            assert all(z.is_integer() for z in (x,y,w,h,c))
            rect.append(list(map(int,(x,y,w,h,c))))
        features.append(rect)
    for off in rng.sample(range(len(features)-15),25):
        jobs.append([model,off,16,features[off:off+16]])
rng.shuffle(jobs)
assert len(set(str(j[3]) for j in jobs))==100
Path('jobs.json').write_text(json.dumps(jobs))
import io
for name,sha in [('fruits','a89b84a58487c8db5a71c65b0c1050d498b801d9'),('baboon','2f98d8359b8d9776b54ba71f6168f2da80aaba96'),('HappyFish','c76288edbfb7105a6ad07b6f3f5b8f2095a1becd')]:
    img=Image.open(io.BytesIO(get('samples/data/'+name+'.jpg',sha))).convert('L').resize((320,128))
    np.save({'baboon':'home','HappyFish':'building'}.get(name,name),np.asarray(img))
print('draw',seed,hashlib.sha256(Path('jobs.json').read_bytes()).hexdigest())
