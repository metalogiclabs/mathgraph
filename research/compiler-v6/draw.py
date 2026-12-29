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
for v in '01':
    old.update(random.Random('440620f14e220f55'+v).sample(sorted(set(pool)-old),25))
assert len(old)==200
if cohort:old.update(random.Random(seed+'0').sample(sorted(set(pool)-old),25))
jobs=[['av1',n,m,graph(n,m)[1]] for n,m in rng.sample(sorted(set(pool)-old),25)]
def get(path,sha):
    url='https://raw.githubusercontent.com/opencv/opencv/4.11.0/'+path
    b=subprocess.check_output(['curl','--retry','4','-fsSL',url])
    assert hashlib.sha1(('blob %d'%len(b)).encode()+bytes([0])+b).hexdigest()==sha
    return b
for k,(model,sha) in enumerate([["frontalcatface","1c38a8bab222c50f2962713930b7e971c6cc3abc"],["eye_tree_eyeglasses","6813d243c77e5c1819a680a60595ae4b4b635272"],["frontalcatface_extended","892d5cb1a14d8dbb41c03e1cf207268ffa80b834"],["russian_plate_number","39f5fcdd8b0de656af7d21ca20dc9cefa3906af1"]][2*cohort:2*cohort+2]):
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
    for off in rng.sample(range(len(features)-15),38-k):
        jobs.append([model,off,16,features[off:off+16]])
rng.shuffle(jobs)
assert len(set(str(j[3]) for j in jobs))==100
Path('jobs.json').write_text(json.dumps(jobs))
import io
images=[["fruits","a89b84a58487c8db5a71c65b0c1050d498b801d9"],["apple","2ff27ee0e10bf9eeb335b3bb28a0c9a91f88dd1a"],["stuff","720d3413c30be99826138d496d93a79b7932f4e8"],["orange","773a846d9f6dc39d684ce8b82482e1a4e2a3772e"],["starry_night","824e0e5a27f100926314a9efaa11a518e2877fb1"]]
for slot,(name,sha) in zip(['fruits','home','building'],[images[0]]+images[1+2*cohort:3+2*cohort]):
    img=Image.open(io.BytesIO(get('samples/data/'+name+'.jpg',sha))).convert('L').resize((320,128))
    np.save(slot,np.asarray(img))
horizons=list(range(4))*25
rng.shuffle(horizons)
Path('horizons.json').write_text(json.dumps(horizons))
print('draw',seed,cohort,hashlib.sha256(Path('jobs.json').read_bytes()).hexdigest())
