"""Finite Boolean decision compiler. Inputs are all answers in unsigned index order."""
from pathlib import Path
import sys,json,time,hashlib

def period(s):
    border=[0]*len(s)
    for i in range(1,len(s)):
        j=border[i-1]
        while j and s[i]!=s[j]: j=border[j-1]
        border[i]=j+int(s[i]==s[j])
    return len(s)-border[-1]

def compile_table(data):
    n=len(data)
    if not (n and n&(n-1)==0 and set(data)<=set([0,1])):
        raise ValueError("need a power of two Boolean domain")
    mask=0
    witnesses=[]
    for i in range(n.bit_length()-1):
        x=next((x for x in range(n) if data[x]!=data[x^(1<<i)]),None)
        if x is not None:
            mask|=1<<i
            witnesses.append([x,x^(1<<i)])
    # Quotient under projection of irrelevant inputs, then identify shared tails.
    candidates=[]
    for m in {mask,n-1}:
        shift=(m&-m).bit_length()-1 if m else 0
        seq=data[:m+1:1<<shift]
        p=period(seq)
        if any(data[x]!=seq[((x&m)>>shift)%p] for x in range(n)):continue
        # Prefer direct addressing when the period costs a division for little saving.
        for size in (p,len(seq)):
            cost=size+(32 if size&(size-1) else 0)
            candidates.append((cost,size,m,shift,seq[:size]))
    _,p,m,s,t=min(candidates)
    return dict(n=n,essential=mask,witnesses=witnesses,mask=m,shift=s,period=p),t

def certificate(name,data,spec,t):
    def bits(v):return sum(b<<i for i,b in enumerate(v))
    n=spec['n']
    return f"""
-- {name}: captured reference and compiled table in little-endian bit order.
theorem eq_{name} : ∀ x : Fin {n},
    bit {bits(data)} x.val =
    bit {bits(t)} (((x.val &&& {spec['mask']}) >>> {spec['shift']}) % {len(t)}) := by
  decide +kernel
#print axioms eq_{name}
"""
if __name__=='__main__':
    cert='import Std\nset_option maxHeartbeats 8000000\ndef bit (v i : Nat) := (v >>> i) % 2\n'
    plans={}
    for name in sys.argv[1:]:
        data=Path(name+'.raw').read_bytes()
        assert len(data)==1024
        a=time.perf_counter_ns()
        spec,t=compile_table(data)
        ns=time.perf_counter_ns()-a
        cert+=certificate(name,data,spec,t)
        Path(name+'.bin').write_bytes(t)
        print('plan',name,spec['essential'],spec['mask'],spec['shift'],len(t),'discovery_ns',ns)
        plans[name]=spec
    Path('plans.json').write_text(json.dumps(plans,sort_keys=True))
    Path('Equiv.lean').write_text(cert)
    print('certificate',hashlib.sha256(cert.encode()).hexdigest())
