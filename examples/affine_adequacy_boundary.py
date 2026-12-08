"""Exposed development model, not native Nyx or autonomous method invention.
Run: python affine_adequacy_boundary.py
"""
from fractions import Fraction
from itertools import combinations
import json


def rank(rows):
    a = [list(map(Fraction, row)) for row in rows]
    pivot = 0
    for col in range(len(a[0])):
        k = next((k for k in range(pivot, len(a)) if a[k][col]), None)
        if k is None:
            continue
        a[pivot], a[k] = a[k], a[pivot]
        for k in range(pivot + 1, len(a)):
            f = a[k][col] / a[pivot][col]
            a[k] = [x - f*y for x, y in zip(a[k], a[pivot])]
        pivot += 1
        if pivot == len(a):
            break
    return pivot


def experiment(n):
    pairs = list(combinations(range(n), 2))
    origin = (0,) * n
    axes = [tuple(s * (k == i) for k in range(n))
            for i in range(n) for s in (-1, 1)]
    old = [origin, *axes]
    # Supply a language, not a winning pair: constant, linear and bilinear terms.
    def features(p):
        return (1, *p, *(p[i]*p[j] for i, j in pairs))
    rows = [features(p) for p in old]
    initial = rank(rows)
    new = []
    # Enumerate pair-support inputs without access to a chosen defect or its oracle.
    candidates = [tuple(int(k in ij) for k in range(n)) for ij in pairs]
    for p in candidates:
        if rank(rows + [features(p)]) > rank(rows):
            new.append(p)
            rows.append(features(p))
    assert rank([list(p) for p in axes]) == n
    assert initial == n + 1
    assert rank(rows) == 1 + n + len(pairs)
    assert len(new) == len(pairs)  # rank deficit is a lower bound on extra scalar observations
    def detected(points, ij):
        i, j = ij
        return any(p[i]*p[j] != 0 for p in points)
    cold = sum(detected(old, ij) for ij in pairs)
    retained = sum(detected(old + new, ij) for ij in pairs)
    ledger = sum(detected(old + candidates, ij) for ij in pairs)
    assert (cold, retained, ledger) == (0, len(pairs), len(pairs))
    # Same full rank still misses a cubic interaction outside the supplied language.
    cubic_missed = None
    if n >= 3:
        def cubic(p):
            return p[0]*p[1]*p[2]
        cubic_missed = all(cubic(p) == 0 for p in old + new)
        assert cubic_missed and cubic((1,)*n) == 1
    return dict(dimension=n, affine_rank=n, initial_feature_rank=initial,
                final_feature_rank=rank(rows), additional_probes=len(new),
                pair_controls=len(pairs), old_detected=cold, expanded_detected=retained,
                equal_information_ledger_detected=ledger, cubic_outside_language_missed=cubic_missed)


if __name__ == '__main__':
    print(json.dumps([experiment(n) for n in range(2, 7)], indent=2))
