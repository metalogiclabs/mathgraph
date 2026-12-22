"""Standalone learner interpreter. Only natural numbers, exact arithmetic."""
import json
import sys
from itertools import pairwise


def run(word, xs):
    stack = []
    for op in word:
        if len(xs) < 4:
            return None
        stack.append((op,xs[-1]))
        row = []
        for a,b in pairwise(xs):
            if op == 'Q':
                if not a or b % a:
                    return None
                row.append(b//a)
            elif op == 'D':
                if b < a:
                    return None
                row.append(b-a)
            else:
                raise ValueError(op)
        xs = row
    if len(xs) < 3 or len(set(xs)) != 1:
        return None
    y = xs[0]
    for op,a in reversed(stack):
        y = a*y if op == 'Q' else a+y
    return y


def predict(program, xs, count):
    xs = list(xs)
    if any(type(x) is not int or x < 0 for x in xs):
        raise ValueError("natural inputs only")
    out = []
    for _ in range(count):
        for word in program:
            y = run(word,xs)
            if y is not None:
                break
        else:
            return None
        out.append(y)
        xs.append(y)
    return out


def main():
    program, rows, count = json.load(sys.stdin)
    print(json.dumps([predict(program,x,count) for x in rows]))


if __name__ == '__main__':
    main()
