"""Compile once from the closed V7 ledger. No access to the trial."""
import json,hashlib
from pathlib import Path

# Before observing any requests, assign twice the probability to each
# successively shorter power-of-two lifetime, up to 128 visits.
weights=[sum(128//d for d in (1,2,4,8,16,32,64,128) if d>=i) for i in range(1,129)]
models={}
for l in Path('../compiler-v7/RESULTS.md').read_text().splitlines():
    if l.startswith('data receipts/v7-'):
        key=('arm' if 'arm' in l else 'x86')+('-clang' if 'clang' in l else '-gcc')
    if l.startswith('timing '):
        models.setdefault(key,[]).append(list(map(int,l.split()[1:])))
assert len(models)==4 and all(len(v)==2 for v in models.values())
proof=['import Life','open Life','set_option maxHeartbeats 50000000',
       'def survival : List Nat := '+str(weights)]
ledger={}
for j,(key,panels) in enumerate(sorted(models.items())):
    def total(i):return sum(p[i] for p in panels)
    # Four times V7's 2^20 positions per visit. Both candidate builds
    # priced as complete blocks, plus a fixed ten milliseconds for pilots.
    generic=4*total(12)//176
    native=4*min(total(3),total(9))//176
    setup=2*total(2)//total(4)+10_000_000
    value=remaining=skip=0
    for w in reversed(weights):
        remaining+=w
        wait=w*generic+value
        buy=w*setup+remaining*min(native,generic)
        value,skip=(buy,0) if buy<wait else (wait,skip+1)
    ledger[key]=[generic,setup,native,value,skip]
    proof.extend([f'def rate{j} : Rate := ⟨{generic},{setup},{native}⟩',
                  f'theorem check{j} : solve rate{j} survival = ({value},{skip}) := by decide +kernel',
                  f'theorem deploy{j} (n : Nat) (bs : List Bool) : cost rate{j} survival {skip} ≤ bill rate{j} survival n bs := by',
                  f'  have h := optimal rate{j} survival n bs',
                  f'  rw [check{j}] at h',
                  '  exact h',f'#print axioms deploy{j}'])
Path('Certified.lean').write_text('\n'.join(proof)+'\n')
b=json.dumps(ledger,sort_keys=True).encode()
Path('policy.json').write_bytes(b)
print('fit',ledger,hashlib.sha256(b).hexdigest())
