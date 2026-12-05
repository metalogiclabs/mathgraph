"""Native replay, no monkeypatch. Independent integer pair-count reference."""
import sys
from fractions import Fraction
import numpy as np
import scipy
from scipy.stats import mannwhitneyu

expect_fixed = sys.argv[1] == "fixed"
print("scipy", scipy.__version__, scipy.__file__, "numpy", np.__version__)
def oracle(x, y):
    y = np.sort(y)
    return int(np.searchsorted(y, x, "left").sum(dtype=np.int64)
               + np.searchsorted(y, x, "right").sum(dtype=np.int64))
failures = []
def check(x, y, expected, method="asymptotic", p=None):
    try:
        res = mannwhitneyu(x, y, method=method, alternative="less")
        correct = (res.statistic == expected and
                   (p is None or np.isclose(res.pvalue, p, rtol=1e-6, atol=0)))
        if not correct:
            failures.append((len(x), len(y), method, expected, str(res)))
        return correct
    except Exception as exc:
        failures.append((len(x), len(y), method, expected, repr(exc)))
        return False

# Reordering changes both the statistic and the exact-test conclusion.
strong = 0
for y0, u in ((50000., 0), (47500.5, 2499)):
    x = np.arange(50000, dtype=np.float32)
    y = np.array([y0], dtype=np.float32)
    assert oracle(x, y) == 2*u
    p = float(Fraction(u+1, 50001))
    for a in (np.roll(x, 3), np.roll(x[::-1], 3)):
        for method in ("asymptotic", "exact", "auto"):
            strong += check(a, y, np.float32(u), method,
                            None if method=="asymptotic" else p)
print("FOCUSED", strong, "/12 passed; failures", failures)
rng = np.random.default_rng(26237)
count = 0
correct = 0
def run(a,b):
    global count, correct
    count += 1
    correct += check(a, b, np.float32(oracle(a,b)/2))
for n in (8192,16384,26783,26804,50000,100000):
    x=np.arange(n,dtype=np.float32)
    for v in (float(n),-0.5,n*.95+.5,n/2+.5):
        b=np.array([v],dtype=np.float32)
        for shift in range(16):
            run(np.roll(x,shift),b)
            run(np.roll(x[::-1],shift),b)
for _ in range(500):
    n,k=rng.integers(1,400,size=2)
    a=rng.integers(-20,21,n).astype(np.float32)
    b=rng.integers(-20,21,k).astype(np.float32)
    run(a,b);run(rng.permutation(a),rng.permutation(b))
for n,k in ((4000,8000),(25000,30000),(50000,50000),(100000,100000),(500000,500000)):
    for scenario in range(6):
        if scenario==0: a=np.arange(n,dtype=np.float32);b=np.arange(k,dtype=np.float32)+n
        elif scenario==1: a=np.arange(n,dtype=np.float32);b=np.arange(k,dtype=np.float32)-k
        elif scenario==2: a=rng.integers(-8,9,n).astype(np.float32);b=rng.integers(-8,9,k).astype(np.float32)
        elif scenario==3: a=np.zeros(n,np.float32);b=np.zeros(k,np.float32)
        elif scenario==4: a=rng.normal(size=n).astype(np.float32);b=rng.normal(size=k).astype(np.float32)
        else: a=rng.integers(0,20,n).astype(np.float32);b=rng.integers(18,40,k).astype(np.float32)
        run(a,b);run(rng.permutation(a),rng.permutation(b));run(b,a)
print("ORACLE", correct, "/", count)
r=np.random.RandomState(0)
a=r.poisson(1,6000).astype(np.float32);b=r.poisson(1,2000).astype(np.float32)
original_ok = check(a,b,np.float32(oracle(a,b)/2))
print("ORIGINAL PR REGRESSION", original_ok)
if expect_fixed:
    assert strong==12 and correct==count and original_ok, failures[:20]
else:
    assert strong<12 and correct<count and original_ok, "Expected negative control did not discriminate"
