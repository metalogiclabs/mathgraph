"""Compile three decision lists on development data only."""
from itertools import product, accumulate
from math import factorial
from random import Random
import json
from mathgraph_check.successor import predict


def words(n):
    return [''.join(x) for x in product('DQ',repeat=n)]


def build(mode):
    program = []
    lineage = []
    raw = [factorial(i+1) for i in range(14)]
    square = [x*x for x in raw]
    for g,row in enumerate([raw,square,list(accumulate(square))]):
        depth = g+2
        pool = words(depth)
        if mode == 'inherit' and program:
            prior = program[-1]
            pool = [prior+c for c in 'DQ']+[c+prior for c in 'DQ']
        elif mode == 'uniform':
            Random(1729+g).shuffle(pool)
        elif mode == 'restart':
            program = []
        candidates = list(dict.fromkeys(pool))[:4]
        if predict(program,row[:10],4) is not None:
            raise ValueError("development predecessor unexpectedly accepted")
        for word in candidates:
            if predict([word],row[:10],4)==row[10:]:
                program = program+[word]
                break
        lineage.append(dict(code=program,proposals=candidates))
    return lineage


if __name__=='__main__':
    print(json.dumps({mode:build(mode) for mode in
                      ['inherit','uniform','restart','retained']},indent=2))
