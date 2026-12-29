import io
import csv,json,random,sys,hashlib,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
import numpy as np
seed=sys.argv[1]
cohort=int(sys.argv[2])
rng=random.Random(seed+str(cohort))
def get(path,sha):
    url='https://raw.githubusercontent.com/opencv/opencv/4.11.0/'+path
    b=subprocess.check_output(['curl','--retry','4','-fsSL',url])
    assert hashlib.sha1(('blob %d'%len(b)).encode()+bytes([0])+b).hexdigest()==sha
    return b
models=[["frontalcatface","1c38a8bab222c50f2962713930b7e971c6cc3abc"],["eye_tree_eyeglasses","6813d243c77e5c1819a680a60595ae4b4b635272"],["frontalcatface_extended","892d5cb1a14d8dbb41c03e1cf207268ffa80b834"],["russian_plate_number","39f5fcdd8b0de656af7d21ca20dc9cefa3906af1"],["frontalface_alt","ade4b2121a68e6967cc558f4393dc8d828cee60e"],["frontalface_alt2","b49cf5df3b0c561c9b3887d5e63a93b813847e18"],["lowerbody","7fa27c7e2a082ad035c9f64c815eeb0dd104d544"],["frontalface_alt_tree","e0420a274333613f57ef8c2661b26780afdde6de"]]
images=[["apple","2ff27ee0e10bf9eeb335b3bb28a0c9a91f88dd1a"],["stuff","720d3413c30be99826138d496d93a79b7932f4e8"],["orange","773a846d9f6dc39d684ce8b82482e1a4e2a3772e"],["starry_night","824e0e5a27f100926314a9efaa11a518e2877fb1"],["board","2e10e6fe2cc5600f3c605a6af760a34b267b1a46"],["butterfly","67d60f05552615d6abef100ca1010409a3d13fa0"],["left01","6ade32006e4af484d433fbde43948fa550ed7768"],["aloeL","4c192768e4ddd2ada20f91a5e0bd3648fbc78818"]]
# Reconstruct the old request offsets to exclude every V7 training block.
prior=random.Random('e377fbc3a26b1c75'+str(cohort))
jobs=[]
for model,sha in models[cohort*4:cohort*4+4]:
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
    pool=list(range(0,len(features)-19,20))
    excluded=prior.sample(pool,2)
    for _ in excluded:
        prior.randrange(16)
        prior.sample(range(16),16)
    for off in rng.sample(sorted(set(pool)-set(excluded)),4):
        raw=features[off:off+16]
        jobs.append([model,off,raw])
assert len(set(json.dumps(x[2]) for x in jobs))==len(jobs)==16
rng.shuffle(jobs)
bands=([(1,3)]*8+[(4,16)]*4+[(17,48)]*2+[(64,128)]*2 if not cohort
       else [(1,4)]*14+[(5,16),(48,128)])
lifetimes=[rng.randint(a,b) for a,b in bands]
rng.shuffle(lifetimes)
trace=[]
for visit in range(max(lifetimes)):
    batch=[i for i,d in enumerate(lifetimes) if visit<d]
    rng.shuffle(batch)
    for i in batch:trace.append([i,rng.randrange(1,4),rng.randrange(2)])
Path('jobs.json').write_text(json.dumps(jobs))
Path('events.json').write_text(json.dumps(trace))
for i,(name,sha) in enumerate(images[cohort*4:cohort*4+4]):
    img=Image.open(io.BytesIO(get('samples/data/'+name+'.jpg',sha))).convert('L').resize((320,128))
    np.save(str(i),np.asarray(img))
print('draw',seed,cohort,lifetimes,len(trace),*[hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ['jobs.json','events.json']])
