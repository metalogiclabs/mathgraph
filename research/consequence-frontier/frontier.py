"""Bounded consequence-frontier experiment. No external project claim."""
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import combinations, product
import argparse
import json
import random
import subprocess

ACTIONS = (0, 1, 2)  # negative, positive, defer
SENSORS = ("alternate", "critical_flag")
MENUS = [()] + [(x,) for x in SENSORS]  # equal cost, budget one

@dataclass(frozen=True)
class Case:
    terms: tuple
    critical: bool
    flag: bool
    family: str

def row(case):
    a, b, c = (float(x) * float(y) for x, y in case.terms)
    native = int((a + b) + c > 0)
    alternate = int((c + b) + a > 0)
    truth = int(sum(Fraction(x) * Fraction(y) for x, y in case.terms) > 0)
    with localcontext() as ctx:
        ctx.prec = 2000
        other = int(sum(Decimal.from_float(float(x)) *
                        Decimal.from_float(float(y)) for x, y in case.terms) > 0)
    assert truth == other
    return dict(native=native, alternate=alternate,
                critical_flag=int(case.flag), truth=truth,
                reference_bit=other, severity=100 if case.critical else 1,
                fallback=5 if case.critical else 10, family=case.family)

def loss(r, action):
    return r["fallback"] if action == 2 else r["severity"] * (r["truth"] != action)

def key(r, menu):
    return (r["native"],) + tuple(r[s] for s in menu)

def groups(rows, menu):
    out = defaultdict(list)
    for r in rows:
        out[key(r, menu)].append(r)
    return out

def metric(costs, objective):
    return (max(costs), sum(costs)) if objective == "worst" else (sum(costs), max(costs))

def fit(rows, objective):
    candidates = []
    for menu in MENUS:
        policy = {k: min(ACTIONS, key=lambda a: metric([loss(r, a) for r in rs], objective))
                  for k, rs in groups(rows, menu).items()}
        costs = [loss(r, policy[key(r, menu)]) for r in rows]
        candidates.append((metric(costs, objective)[0], len(menu), menu, policy))
    _, _, menu, policy = min(candidates, key=lambda c: c[:3])
    return menu, policy

def independent_optimum(rows, objective):
    """Enumerate every decoder on every observed fiber; no greedy fit."""
    best = None
    for menu in MENUS:
        fibers = groups(rows, menu)
        for choices in product(ACTIONS, repeat=len(fibers)):
            assignment = dict(zip(fibers, choices))
            cs = [loss(r, assignment[key(r, menu)]) for r in rows]
            value = max(cs) if objective == "worst" else sum(cs)
            best = value if best is None else min(value, best)
    return best

def evaluate(rows, menu, policy):
    decisions = [policy.get(key(r, menu), 2) for r in rows]
    costs = [loss(r, a) for r, a in zip(rows, decisions)]
    return dict(n=len(rows), worst=max(costs), total=sum(costs),
                high_errors=sum(a != 2 and a != r["truth"] and r["severity"] == 100
                                for r, a in zip(rows, decisions)),
                wrong=sum(a != 2 and a != r["truth"] for r, a in zip(rows, decisions)),
                defer=decisions.count(2),
                unknown=sum(key(r, menu) not in policy for r in rows))

def make(v, critical=False, flag=None, family="sum"):
    return Case(tuple((float(t), 1.0) for t in v), critical,
                critical if flag is None else flag, family)

def training():
    out = []
    # Distinct, reproducible scales. Low-stakes errors dominate by count.
    for k in range(54, 274):
        m = float(2**k)
        out += [make((1, m, -m)), make((0, m, -m))]
    # Critical cases share the same two native verdicts but disagree in truth.
    m = float(2**54)
    out += [make((m, 1, -m), True), make((m, -1, -m), True)]
    # Positive and negative unambiguous controls.
    out += [make((1, 1, 1)), make((-1, -1, -1))]
    return out

def transfer(seed):
    rng = random.Random(seed)
    out = []
    for _ in range(128):
        k = rng.randrange(300, 1024)
        m = float(2**k)
        out += [make((1, m, -m), family="unseen-scale"),
                make((0, m, -m), family="unseen-scale"),
                make((m, 1, -m), True, family="unseen-scale"),
                make((m, -1, -m), True, family="unseen-scale")]
        # Unseen dot-product source: cancellation after rounded multiplication.
        a = float(2**rng.randrange(27, 52))
        out += [Case(((a+1, -(a-1)), (a, a), (0., 1.)), True, True, "dot-product"),
                Case(((a+1, a-1), (-a, a), (0., 1.)), True, True, "dot-product")]
    rng.shuffle(out)
    return out

def verify_native(cases, rows, exe):
    text = "".join(" ".join(str(float(t)) for pair in c.terms for t in pair)+"\n"
                   for c in cases)
    result = subprocess.run([exe], input=text, text=True, capture_output=True, check=True)
    got = [tuple(map(int, s.split())) for s in result.stdout.splitlines()]
    expected = [(r["native"], r["alternate"]) for r in rows]
    assert got == expected, (len(got), len(expected))
    return len(got)

def finite_check(seed):
    rng = random.Random(seed)
    for _ in range(100):
        rows = [dict(native=rng.randrange(2), alternate=rng.randrange(2),
                     critical_flag=rng.randrange(2), truth=rng.randrange(2),
                     severity=rng.randrange(1, 101), fallback=rng.randrange(1, 101))
                for _ in range(12)]
        for obj in ("worst", "mean"):
            m, p = fit(rows, obj)
            d = evaluate(rows, m, p)
            assert d["worst" if obj == "worst" else "total"] == independent_optimum(rows, obj)
    return 200


def repair_audit(rows, bound=5):
    """Audits expanded model, not the original frozen transfer result.

    Intersect action menus and retain a smallest unsplittable subset.
    The extra reference bit is independently computed, but its acquisition
    cost is NOT measured and it is not an equal-budget baseline.
    """
    menu = SENSORS
    fibers = groups(rows, menu)
    smallest = None
    for observed, rs in fibers.items():
        representatives = {}
        for r in rs:
            allowed = frozenset(a for a in ACTIONS if loss(r, a) <= bound)
            representatives.setdefault(allowed, r)
        for size in range(1, len(representatives) + 1):
            for subset in combinations(representatives, size):
                if not set.intersection(*(set(s) for s in subset)):
                    candidate = (size, observed, [
                        dict(allowed=sorted(s), row=representatives[s]) for s in subset])
                    if smallest is None or size < smallest[0]:
                        smallest = candidate
            if smallest is not None and smallest[0] <= size:
                break
    assert smallest is not None
    size, observed, witness = smallest
    # Check minimality on this concrete witness without using the search.
    assert all(set.intersection(*(set(w["allowed"]) for j, w in enumerate(witness) if j != i))
               for i in range(size))
    exact_worst = max(min(max(loss(r, a) for r in rs) for a in ACTIONS)
                      for rs in fibers.values())
    # The added bit is measured by Decimal, scored against Fraction.
    exact_losses = [loss(r, r["reference_bit"]) for r in rows]
    return dict(original_menu=list(menu), bound=bound, smallest_blocker=size,
                common_observation=observed, witness=witness,
                best_possible_worst_with_original_menu=exact_worst,
                added_reference_bit_worst=max(exact_losses),
                additional_binary_labels_minimum=1 if exact_worst > bound and max(exact_losses) <= bound else None)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--native", required=True)
    args = parser.parse_args()
    train = training()
    holdout = transfer(args.seed)
    # Deliberate model expansion: critical loss is real but the flag is wrong.
    outside = [Case(c.terms, True, False, "unreliable-flag")
               for c in holdout if c.critical]
    all_cases = train + holdout + outside
    all_rows = [row(c) for c in all_cases]
    n, h = len(train), len(holdout)
    tr, ho, oo = all_rows[:n], all_rows[n:n+h], all_rows[n+h:]
    report = dict(seed=args.seed, independent_native_comparisons=verify_native(
        all_cases, all_rows, args.native), independent_optimum_checks=finite_check(args.seed),
        training=len(tr), holdout=len(ho), model_expansion=len(oo), methods={})
    for obj in ("worst", "mean"):
        menu, policy = fit(tr, obj)
        before = evaluate(tr, menu, policy)
        assert before["worst" if obj == "worst" else "total"] == independent_optimum(tr, obj)
        report["methods"][obj] = dict(menu=menu,
            policy={str(k): v for k, v in policy.items()}, train=before,
            holdout=evaluate(ho, menu, policy), expanded=evaluate(oo, menu, policy))
    # Conventional baseline trusts the native verdict; no additional observation.
    baseline = {(0,): 0, (1,): 1}
    report["methods"]["native"] = dict(menu=[], train=evaluate(tr, (), baseline),
        holdout=evaluate(ho, (), baseline), expanded=evaluate(oo, (), baseline))
    report["transfer_gate"] = (
        report["methods"]["worst"]["holdout"]["worst"] <= report["methods"]["worst"]["train"]["worst"]
        and report["methods"]["worst"]["holdout"]["high_errors"] == 0)
    report["model_expansion_gate"] = (
        report["methods"]["worst"]["expanded"]["worst"] <= report["methods"]["worst"]["train"]["worst"])
    report["expanded_repair_audit"] = repair_audit(tr + ho + oo)
    print(json.dumps(report, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
