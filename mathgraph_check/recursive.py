"""Exact, bounded discovery of adjacent transforms and rational readouts."""
import json
import operator
import sys
from fractions import Fraction as F
from .recursive_vm import evaluate

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}
SEED = ("", False)


def solve(rows, width):
    """Online elimination. Reject inconsistent and rank-deficient systems."""
    basis = {}
    for row in rows:
        for j in range(width):
            if not row[j]:
                continue
            if j not in basis:
                basis[j] = [x/row[j] for x in row]
                break
            row = [x-row[j]*b for x, b in zip(row, basis[j])]
        else:
            if row[-1]:
                return None
    if len(basis) != width:
        return None
    x = [F(0)]*width
    for j in reversed(range(width)):
        x[j] = basis[j][-1]-sum(a*b for a, b in zip(basis[j], x))
    return x


def fit(schema, samples):
    ops, rational = schema
    y = list(map(F, samples))
    starts = []
    for op in ops:
        if len(y) < 2 or (op in "*/" and 0 in y[:-1]):
            return None
        starts.append(str(y[0]))
        y = [OPS[op](b, a) for a, b in zip(y, y[1:])]
    for total in range(11 if rational else 6):
        if len(y) <= total+1:
            break
        for k in range(max(0, total-5), min(total, 5 if rational else 0)+1):
            d = total-k
            rows = ([F(n**i) for i in range(d+1)] +
                    [-v*n**i for i in range(1,k+1)] + [v] for n,v in enumerate(y))
            x = solve(rows, total+1)
            if x is None:
                continue
            m = dict(ops=ops, starts=starts, p=list(map(str,x[:d+1])),
                     q=["1"]+list(map(str,x[d+1:])))
            try:
                if evaluate(m,len(samples)) == list(map(F,samples)):
                    return m
            except ZeroDivisionError:
                continue
    return None


def children(schema):
    ops, rational = schema
    if not rational:
        yield ops, True
    for op in OPS:
        yield ops+op, rational


def grow(parent, samples):
    for schema in [parent, *children(parent)]:
        model = fit(schema, samples)
        if model:
            return schema, model
    return None


def main():
    task = json.load(sys.stdin)
    result = grow(tuple(task.get("parent", SEED)), task["samples"])
    print(json.dumps(result if result else {"status": "UNKNOWN"}))
