import csv,json,random,sys,hashlib,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
import numpy as np
seed=sys.argv[1]
cohort=int(sys.argv[2])
rng=random.Random(seed+str(cohort))
# Use V3's original pinned coefficient extraction, stopping before the V3 draw.
source=Path('../compiler-v3/extract.py').read_text()
exec(source.split('seed=sys.argv')[0])
old={(int(r['width']),int(r['outputs'])) for r in csv.DictReader(open('../compiler-v3/local-medians.csv'))}
assert len(old)==100
old.update(random.Random('ce2f6e369c1afbd4').sample(sorted(set(pool)-old),25))
old.update(random.Random('6d23167f68f20bbd').sample(sorted(set(pool)-old),25))
assert len(old)==150
if cohort:old.update(random.Random(seed+'0').sample(sorted(set(pool)-old),25))
jobs=[['av1',n,m,graph(n,m)[1]] for n,m in rng.sample(sorted(set(pool)-old),25)]
def get(path,sha):
    url='https://raw.githubusercontent.com/opencv/opencv/4.11.0/'+path
    b=subprocess.check_output(['curl','--retry','4','-fsSL',url])
    assert hashlib.sha1(('blob %d'%len(b)).encode()+bytes([0])+b).hexdigest()==sha
    return b
for model,sha in [["frontalface_alt","ade4b2121a68e6967cc558f4393dc8d828cee60e"],["frontalface_alt2","b49cf5df3b0c561c9b3887d5e63a93b813847e18"],["lowerbody","7fa27c7e2a082ad035c9f64c815eeb0dd104d544"],["frontalface_alt_tree","e0420a274333613f57ef8c2661b26780afdde6de"],["righteye_2splits","db4571cde604f8089dc563a5d5652b79e246483d"],["lefteye_2splits","9a9ef58fb7438c324c373442189a9bc1cadb947b"]][3*cohort:3*cohort+3]:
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
images=[["fruits","a89b84a58487c8db5a71c65b0c1050d498b801d9"],["board","2e10e6fe2cc5600f3c605a6af760a34b267b1a46"],["butterfly","67d60f05552615d6abef100ca1010409a3d13fa0"],["left01","6ade32006e4af484d433fbde43948fa550ed7768"],["aloeL","4c192768e4ddd2ada20f91a5e0bd3648fbc78818"]]
for slot,(name,sha) in zip(['fruits','home','building'],[images[0]]+images[1+2*cohort:3+2*cohort]):
    img=Image.open(io.BytesIO(get('samples/data/'+name+'.jpg',sha))).convert('L').resize((320,128))
    np.save(slot,np.asarray(img))
horizons=list(range(4))*25
rng.shuffle(horizons)
Path('horizons.json').write_text(json.dumps(horizons))
print('draw',seed,cohort,hashlib.sha256(Path('jobs.json').read_bytes()).hexdigest())
