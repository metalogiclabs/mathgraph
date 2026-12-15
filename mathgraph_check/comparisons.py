"""Compare a reviewed set of downstream decisions. Agreement is advisory."""

import json
import subprocess

from . import casebook
from .assurance_history import identifier


def key(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def load(raw):
    doc = casebook.parse(raw)
    if (not isinstance(doc, dict) or set(doc) != {"version", "claim", "consumer", "pairs"}
            or type(doc["version"]) is not int or doc["version"] != 2
            or not isinstance(doc["pairs"], dict) or not 1 <= len(doc["pairs"]) <= 1024
            or not all(isinstance(s, str) and s.strip() and len(s) <= 200
                       for s in (doc["claim"], doc["consumer"]))):
        raise ValueError("expected a version 2 claim, consumer and named pairs")
    inputs, seen = set(), set()
    for name, pair in doc["pairs"].items():
        if not name.strip() or len(name) > 100 or not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("each named pair needs two inputs")
        edge = frozenset(map(key, pair))
        if len(edge) != 2 or edge in seen or any(len(x) > 512 for x in edge):
            raise ValueError("expected distinct bounded inputs and unique pairs")
        seen.add(edge)
        inputs.update(edge)
    if len(inputs) > 1024:
        raise ValueError("too many distinct observations")
    return {**doc, "inputs": sorted(inputs)}


def measure(root, checker, plan, timeout):
    inputs = {str(i): casebook.parse(x) for i, x in enumerate(plan["inputs"])}
    values = casebook.measure(root, checker, plan["claim"], inputs, timeout)
    if any(len(key(v)) > 512 for v in values.values()):
        raise ValueError("comparison output too large")
    return {x: values[str(i)] for i, x in enumerate(plan["inputs"])}


def compare(plan, before, now, oracle=None, *, allow_partial=False):
    inputs = set(plan["inputs"])
    for values in (before, now):
        if not isinstance(values, dict) or values.keys() != inputs:
            raise ValueError("expected exactly the declared observations")
    if oracle is not None and (not isinstance(oracle, dict) or not oracle or not oracle.keys() <= inputs):
        raise ValueError("oracle must name a nonempty subset of observations")
    if oracle is not None and not allow_partial and oracle.keys() != inputs:
        raise ValueError("incomplete oracle")

    differences = []
    resolved = 0
    for name, pair in plan["pairs"].items():
        a, b = map(key, pair)
        existing = key(before[a]) != key(before[b])
        if key(now[a]) != key(now[b]):
            differences.append((existing, len(a) + len(b), name))
        elif existing:
            resolved += 1
    report = {"consumer": plan["consumer"], "probed": len(inputs),
              "comparisons": len(plan["pairs"]), "disagreements": len(differences),
              "new_disagreements": sum(not row[0] for row in differences),
              "resolved_disagreements": resolved, "observations_sha256": identifier(now),
              "status": "NO_DISTINCTION_FOUND"}
    if differences:
        _, _, name = min(differences)
        pair = plan["pairs"][name]
        report.update(status="CANDIDATE", comparison=name, inputs=pair,
                      previous=[before[key(x)] for x in pair], observed=[now[key(x)] for x in pair])
    if oracle is not None:
        misses = [k for k in oracle if key(now[k]) != key(oracle[k])]
        report.update(oracle_checks=len(oracle), oracle_misses=len(misses))
        if misses:
            k = min(misses, key=lambda x: (len(x), x))
            report.update(status="CANDIDATE", counterexample={
                "input": casebook.parse(k), "expected": oracle[k], "observed": now[k]})
    return report


def inspect(root, checker, probe, timeout):
    try:
        now = measure(root, checker, probe["plan"], timeout)
        return compare(probe["plan"], probe["before"], now)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return {"status": "UNKNOWN", "reason": str(exc)[:300]}


def replay(args):
    try:
        plan = load(args.plan.read_bytes())
        before, now = (casebook.parse(p.read_bytes()) for p in (args.before, args.after))
        oracle = casebook.parse(args.oracle.read_bytes()) if args.oracle else None
        if args.oracle and oracle is None:
            raise ValueError("expected an oracle object")
        report = compare(plan, before, now, oracle, allow_partial=args.allow_partial_oracle)
        report.update(plan_sha256=identifier(plan), before_sha256=identifier(before))
        if oracle is not None:
            report["oracle_sha256"] = identifier(oracle)
    except (OSError, ValueError) as exc:
        report = {"status": "UNKNOWN", "reason": str(exc)[:300]}
    print(key(report))
    return {"NO_DISTINCTION_FOUND": 0, "CANDIDATE": 1, "UNKNOWN": 2}[report["status"]]
