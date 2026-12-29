import subprocess,json,sys,secrets,hashlib
from pathlib import Path

def python(script,jobs,*args):
    return subprocess.check_output([sys.executable,script,*args],input=json.dumps(jobs).encode())

def draw(seed):
    subprocess.run(['node','challenge.mjs',seed],check=True,stdout=subprocess.DEVNULL)
    return json.loads(Path('tasks.json').read_text())[7:]

prior=['a47381680d7dcee78929892804c3c2e4','9d7f13411a2fc7f010977e7e0bf2354a','aa8932b7c01925ba1c7c611077822ce9']
train=sum((draw(s) for s in prior),[])
print(python('stopping.py',train,'train').decode(),flush=True)
lock=Path('policy.json').read_bytes()
seed=sys.argv[1] if len(sys.argv)>1 else secrets.token_hex(16)
print('seed',seed,flush=True)
fresh,second,shift=[draw(hashlib.sha256((seed+str(i)).encode()).hexdigest()) for i in range(3)]
for j in shift:
    j['uses']={1:2,4:10,25:75,500:1000}[j['uses']]
    j['price']=[2*c for c in j['price']]
    j['setup']=[3*c for c in j['setup']]
jobs=train+fresh+second+shift
Path('live.json').write_bytes(python('stopping.py',jobs,'apply'))
assert Path('policy.json').read_bytes()==lock
# Counterfactuals are computed only after every decision is sealed.
Path('tasks.json').write_text(json.dumps(jobs))
Path('answers.json').write_bytes(python('total.py',jobs))
subprocess.run(['node','stopcheck.mjs',str(len(train))],check=True)
