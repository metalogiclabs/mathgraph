"""Independent exact-arithmetic replay of generic mathematical certificates.

Not an airframe model, flight test, CFD solver, or optimizer.
"""
import itertools
import json
import random


def moments(samples):
    return [sum(a * x**k for a, x in samples) for k in range(4)]


def main():
    pair_cases = 0
    equality_cases = 0
    for a, b, x, y in itertools.product(range(1, 17), range(1, 17),
                                        range(33), range(33)):
        m0, _, m2, m3 = moments([(a, x), (b, y)])
        residual = m0*m3*m3 - m2**3
        factored = a*b*(x-y)**2*(a*x**3*(x+2*y)+b*y**3*(y+2*x))
        assert residual == factored >= 0
        assert (residual == 0) == (x == y)
        equality_cases += residual == 0
        pair_cases += 1

    rng = random.Random(73109)
    trials = 100_000
    for k in range(trials):
        n = rng.randint(1, 16)
        samples = [(rng.randrange(0, 64), rng.randrange(0, 128))
                   for _ in range(n)]
        m0, m1, m2, m3 = moments(samples)
        r = rng.randrange(128)
        assert m0*m3**2 >= m2**3
        assert m1*m3 >= m2**2  # independent Cauchy-Schwarz check
        assert m0*m2 >= m1**2
        assert 2*m3 - 3*r*m2 + r**3*m0 == sum(
            a*(x-r)**2*(2*x+r) for a,x in samples)
        assert 2*m3 - 3*r*m2 + r**3*m0 >= 0
        positive_values = {x for a,x in samples if a > 0}
        assert (m0*m3**2 == m2**3) == (len(positive_values) <= 1)

    interval_cases = 0
    dispositions = {"strictly_better": 0, "never_strictly_better": 0, "unknown": 0}
    for i, j in itertools.product(range(1, 9), repeat=2):
        for l, h, p, q in itertools.product(range(6), repeat=4):
            if l > h or p > q:
                continue
            outcomes = {i+a < j+b for a in range(l, h+1) for b in range(p, q+1)}
            rank = ("strictly_better" if i+h < j+p else
                    "never_strictly_better" if i+l >= j+q else "unknown")
            expected = ("strictly_better" if outcomes == {True} else
                        "never_strictly_better" if outcomes == {False} else "unknown")
            assert rank == expected
            dispositions[rank] += 1
            interval_cases += 1

    result = {"scope": "generic finite nonnegative moments and independent intervals",
              "two_sample_cases": pair_cases, "two_sample_equalities": equality_cases,
              "multi_sample_cases": trials, "seed": 73109,
              "interval_cases": interval_cases, "interval_dispositions": dispositions,
              "total": pair_cases + trials + interval_cases, "failures": 0}
    print(json.dumps(result, indent=2, sort_keys=True))
    with open("verification.json", "w") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
