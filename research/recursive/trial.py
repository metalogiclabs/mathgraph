import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from fractions import Fraction as F
from pathlib import Path
from math import factorial as fact, comb, prod
from mathgraph_check import recursive_vm as vm
from mathgraph_check.recursive import grow, fit, SEED

N, END = 16, 32
# Development curricula and deliberately separate prefix producers.
dev = [lambda n: fact(n+1), lambda n: comb(2*n,n),
       lambda n: prod((2*k+1)*comb(2*k,k)**2 for k in range(n))]
tests = [
    [lambda n: prod(range(1,2*n,2)), lambda n: fact(n)**2],
    [lambda n: comb(2*n,n)//(n+1), lambda n: fact(3*n)//fact(n)**3],
    [lambda n: prod(fact(3*k+1) for k in range(n))//prod(fact(n+k) for k in range(n)),
     lambda n: prod(comb(2*k,k)//(k+1) for k in range(n))]]
baseline = [('/'*i,True) for i in range(3)]


def cold(model, size):
    with tempfile.TemporaryDirectory() as tmp:
        path = shutil.copy(vm.__file__, tmp)
        return json.loads(subprocess.check_output(
            [sys.executable,'-ISB',path],cwd=tmp,input=json.dumps([model,size]),text=True))


def check(ok):
    if not ok:
        raise ValueError('failed qualification')


def measure(fn,*args):
    start = time.perf_counter()
    out = fn(*args)
    print(fn.__name__, round(time.perf_counter()-start,5),flush=True)
    return out


def scratch(samples):
    for schema in baseline:
        m = fit(schema,samples)
        if m:
            return m


def trial():
    previous = json.loads(Path('../reflect/negative.json').read_text())
    xs = previous['xs']
    check(len(set(xs)) == len(xs) == len(previous['ys']) == 39)
    check(all(F(v)!=fact(i) for i,v in zip(xs,previous['ys'])))
    parent = SEED
    results = []
    for g, source in enumerate(dev):
        data = list(map(source,range(N)))
        check(fit(parent,data) is None)
        schema, model = measure(grow,parent,data)
        print(g+1,schema,model,flush=True)
        check(json.loads(subprocess.check_output(['mathgraph-recursive'],
              input=json.dumps(dict(parent=parent,samples=data)),text=True)) == [list(schema),model])
        if g:
            reduced = tuple(results[-1]['parent'])
            removed = measure(grow,reduced,data)
            print('ablation',removed)
            check(removed is None and grow(parent,data)==(schema,model))
        check(cold(model,45)==list(map(str,map(source,range(45)))))
        if not g:
            check(all(1<=i<=45 for i in xs))
        record = dict(parent=parent,schema=schema,model=model,forecasts=[])
        for task in tests[g]:
            prefix = list(map(task, range(N)))
            m = measure(fit,schema,prefix)
            control = measure(scratch,prefix)
            check(m and control and fit(parent,prefix) is None)
            forecast = measure(cold,m,END)
            check(forecast==cold(control,END))
            record['forecasts'].append(dict(model=m,values=forecast,baseline=control))
        results.append(record)
        parent = schema
    fib = [1,1]
    while len(fib)<N:
        fib.append(sum(fib[-2:]))
    check(all(fit(r['schema'],fib) is None for r in results))
    return json.dumps(results,sort_keys=True,indent=2)+'\n'


if __name__ == '__main__':
    predictions = trial()
    print('forecast digest',hashlib.sha256(predictions.encode()).hexdigest())
    if sys.argv[1:] == ['freeze']:
        with open('predictions.json','x') as out:
            out.write(predictions)
    else:
        check(predictions==Path('predictions.json').read_text())
