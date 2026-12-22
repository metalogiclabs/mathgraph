"""Seeded blind selection. This process only supplies prefixes."""
import hashlib
import json
import math
import sys
import tempfile
import shutil
import subprocess
from pathlib import Path


def select(seed):
    population = [(a,b,c,d) for a in range(2,7) for b in range(2,12)
                  for c in range(2,7) for d in range(2,12)]
    return sorted(population,key=lambda t: hashlib.sha256((seed+str(t)).encode()).digest())[:16]


def prefix(t,k):
    a,b,c,d = t
    x = 1
    s = 0
    row = []
    for n in range(10):
        s += x
        row.append([x,x,s,math.comb(2*(n+a*12+b)+c,n+a*12+b)*d][k])
        x *= (a*n+b)*((c*n+d) if k in (1,2) else 1)
    return row


def cold(program, rows):
    with tempfile.TemporaryDirectory() as tmp:
        p = shutil.copy('../../mathgraph_check/successor.py',tmp)
        return json.loads(subprocess.check_output([sys.executable,'-ISB',p],
            input=json.dumps([program,rows,4]),cwd=tmp,text=True))


def draw(seed):
    programs = json.loads(Path('programs.json').read_text())
    rows = [prefix(t,k) for t in select(seed) for k in range(4)]
    unique = {tuple(g['code']) for lineage in programs.values() for g in lineage}
    predictions = {','.join(code): cold(code,rows) for code in sorted(unique)}
    return json.dumps(dict(seed=seed,rows=rows,predictions=predictions),sort_keys=True)


if __name__ == '__main__':
    print(draw(sys.argv[1]))
