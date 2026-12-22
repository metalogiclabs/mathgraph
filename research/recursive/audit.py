"""Standalone oracle and certificate emitter. Imports neither model nor fitter."""
import hashlib
import json
from fractions import Fraction
from math import comb, factorial, lcm, prod
from pathlib import Path

raw = Path("predictions.json").read_bytes()
if hashlib.sha256(raw).hexdigest() != '420370ad91381fa089f1dc7a187216614ae07989b2f2d0a1686dc06308ff81d0':
    raise ValueError("forecast drift")
records = json.loads(raw)
cat = [1]
asm = [1]
for n in range(31):
    cat.append(sum(a*b for a,b in zip(cat, reversed(cat))))
    asm.append(Fraction(asm[-1]*factorial(3*n+1)*factorial(n),
                        factorial(2*n+1)*factorial(2*n)))
oracles = [lambda n: factorial(2*n)//(2**n*factorial(n)),
           lambda n: prod(k*k for k in range(1,n+1)),
           cat.__getitem__, lambda n: comb(3*n,n)*comb(2*n,n),
           asm.__getitem__, lambda n: prod(cat[:n])]
lines = ['import Std','namespace Audit']
for i, oracle in enumerate(oracles):
    task = records[i//2]['forecasts'][i%2]
    values = [str(oracle(n)) for n in range(32)]
    if values != task['values']:
        raise ValueError((i,values))
    print('oracle',i+1,'16/16 withheld')
    m = task['model']
    depth = len(m['ops'])
    if m['ops'] not in ('/', '//') or m['starts'] != values[:depth]:
        raise ValueError(m)
    scale = lcm(*(Fraction(x).denominator for x in m['p']+m['q']))
    for name in ['p','q']:
        cs = [Fraction(c)*scale for c in m[name]]
        if any(c<0 or c.denominator!=1 for c in cs):
            raise ValueError(cs)
        expr = ' + '.join(f'{c} * n^{k}' for k,c in enumerate(cs))
        lines.append(f'def {name}{i} (n : Nat) := {expr}')
    for n in range(32-depth):
        a,b = values[n:n+2]
        lhs,rhs = (b,a) if depth==1 else (values[n+2],f'{b}^2')
        den = f'q{i} {n}' if depth==1 else f'({a} * q{i} {n})'
        lines.append(f'theorem case_{i}_{n} : 0 < {den} ∧ {lhs} * {den} = {rhs} * p{i} {n} := by decide +kernel')
lines.append('end Audit')
Path('Certificates.lean').write_text('\n'.join(lines)+'\n')
