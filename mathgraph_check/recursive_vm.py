"""Cold evaluator. No discovery or training imports."""
import json
import sys
from fractions import Fraction as F


def evaluate(model, size):
    def poly(coeff, n):
        return sum(F(c)*n**i for i, c in enumerate(coeff))

    ops = model["ops"]
    values = [poly(model["p"], n)/poly(model["q"], n)
              for n in range(size-len(ops))]
    for op, start in reversed(list(zip(ops, model["starts"], strict=True))):
        row = [F(start)]
        for r in values:
            a = row[-1]
            row.append({"+": lambda: r-a, "-": lambda: r+a,
                        "*": lambda: r/a, "/": lambda: r*a}[op]())
        values = row
    return values[:size]


if __name__ == "__main__":
    print(json.dumps(list(map(str, evaluate(*json.load(sys.stdin))))))
