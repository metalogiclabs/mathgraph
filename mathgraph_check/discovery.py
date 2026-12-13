"""Find untested distinctions. A fitted pattern never becomes a requirement."""
from itertools import combinations
from functools import reduce
from operator import or_, xor

from .change_scope import key, require
from . import casebook


def comparisons(doc, labels):
    """Compile proposed equalities into one batch, sharing common observations."""
    require(set(doc) == {"version", "claim", "consumer", "pairs"}
            and isinstance(doc["claim"], str) and doc["claim"] in labels
            and isinstance(doc["consumer"], str) and doc["consumer"].strip()
            and len(doc["consumer"]) <= 200
            and isinstance(doc["pairs"], dict) and 0 < len(doc["pairs"]) <= 1024,
            "expected a consumer and named comparisons for an enrolled claim")
    inputs, seen = set(), set()
    for name, pair in doc["pairs"].items():
        require(name.strip() and len(name) <= 100 and isinstance(pair, list)
                and len(pair) == 2, "expected two inputs per comparison")
        edge = frozenset(map(key, pair))
        require(len(edge) == 2 and edge not in seen and all(len(x) <= 512 for x in edge),
                "expected distinct, bounded comparison inputs and unique pairs")
        seen.add(edge)
        inputs.update(edge)
    require(len(inputs) <= 1024, "too many distinct observations")
    return doc, sorted(inputs)


def compare(plan, now):
    before = plan["before"]
    differences = []
    for name, pair in plan["pairs"].items():
        a, b = map(key, pair)
        if key(now[a]) != key(now[b]):
            existing = key(before[a]) != key(before[b])
            differences.append((existing, len(a) + len(b), name))
    report = {"consumer": plan["consumer"], "probed": len(now),
              "comparisons": len(plan["pairs"]), "disagreements": len(differences),
              "new_disagreements": sum(not row[0] for row in differences)}
    if not differences:
        return {**report, "status": "NO_DISTINCTION_FOUND"}
    _, _, name = min(differences)
    pair = plan["pairs"][name]
    return {**report, "status": "CANDIDATE", "comparison": name, "inputs": pair,
            "previous": [before[key(x)] for x in pair], "observed": [now[key(x)] for x in pair],
            "question": "Should these paths agree for this consumer? Verify both before editing."}


def load(raw, labels):
    doc = casebook.parse(raw)
    if isinstance(doc, dict) and type(doc.get("version")) is int and doc["version"] == 2:
        return comparisons(doc, labels)
    require(isinstance(doc, dict) and set(doc) == {"version", "claim", "domain", "anchors"}
            and type(doc["version"]) is int and doc["version"] == 1
            and isinstance(doc["claim"], str) and doc["claim"] in labels, "invalid discovery plan")
    anchors = doc["anchors"]
    domain = doc["domain"]
    require(isinstance(domain, dict) and len(domain) == 1 and isinstance(anchors, dict)
            and 0 < len(anchors) <= 1024, "expected a bounded domain and anchors")
    if "bits" in domain:
        width = domain["bits"]
        require(type(width) is int and 1 <= width <= 10 and
                all(len(x) == width and set(x) <= {"0", "1"} for x in anchors), "invalid bits")
        inputs = {x[:i] + str(1 - int(x[i])) + x[i+1:] for x in anchors for i in range(width)}
        return doc, sorted(inputs.union(anchors))
    atoms = domain.get("subsets")
    require(isinstance(atoms, str) and 2 <= len(atoms) <= 10 and atoms.isascii()
            and atoms.isalpha() and atoms == "".join(sorted(set(atoms))), "expected sorted letters")
    inputs = ["".join(v) for n in range(len(atoms)+1) for v in combinations(atoms, n)]
    require(set(atoms) <= anchors.keys() <= set(inputs), "need each singleton and canonical inputs")
    require(all(type(v) is int and 0 <= v < 2**63 for v in anchors.values()) or
            all(isinstance(v, str) and len(v) <= 64 and v == "".join(sorted(set(v)))
                for v in anchors.values()), "expected nonnegative integers or sorted character sets")
    return doc, inputs


def measure(root, checker, plan, timeout):
    inputs = {str(i): x for i, x in enumerate(plan["inputs"])}
    if plan.get("version") == 2:
        inputs = {i: casebook.parse(x) for i, x in inputs.items()}
    values = casebook.measure(root, checker, plan["claim"], inputs, timeout)
    require(all(len(key(v)) <= 512 for v in values.values()), "discovery output too large")
    return {x: values[str(i)] for i, x in enumerate(plan["inputs"])}


def patterns(anchors):
    if isinstance(next(iter(anchors.values())), str):
        rules = {"union": lambda vs: "".join(sorted(set("".join(vs))))}
    else:
        rules = {"sum": sum, "maximum": lambda vs: max(vs, default=0),
                 "bitwise-or": lambda vs: reduce(or_, vs, 0),
                 "bitwise-xor": lambda vs: reduce(xor, vs, 0)}
    return {name: f for name, f in rules.items()
            if all(f([anchors[k] for k in x]) == y for x, y in anchors.items())}


def analyze(plan, now):
    if plan.get("version") == 2:
        return compare(plan, now)
    anchors = plan["anchors"]
    report = {"probed": len(now), "status": "CANDIDATE"}
    if any(key(now[x]) != key(y) for x, y in anchors.items()):
        return {**report, "status": "UNKNOWN", "reason": "check supplied anchors first"}
    if "bits" in plan["domain"]:
        old = plan["before"]
        # For positive flags only, de-prioritize a merge if another changed
        # example already demonstrates the same transition on a subset.
        transitions = {}
        for x in anchors:
            transitions.setdefault((key(old[x]), key(now[x])), set()).add(int(x, 2))
        lower_priority = set()
        # A more specific anchor with the opposite result defeats a
        # generic subset explanation. Keep maximal matching anchors only.
        def explained(mask, old_value, new_value):
            matching = transitions.get((old_value, new_value), ())
            if not any(k and k & mask == k for k in matching):
                return False
            relevant = [int(z, 2) for z in anchors if int(z, 2) & mask == int(z, 2)]
            return all(k in matching or any(k != j and k & j == k for j in relevant)
                       for k in relevant)

        for x in sorted(anchors):
            if key(now[x]) == key(old[x]):
                continue
            for i, bit in enumerate(x):
                y = x[:i] + str(1 - int(bit)) + x[i+1:]
                if (y not in anchors and key(old[x]) != key(old[y])
                        and key(now[y]) == key(now[x]) and key(now[y]) != key(old[y])):
                    mask = int(y, 2)
                    if explained(mask, key(old[y]), key(now[y])):
                        lower_priority.add(y)
                        continue
                    return {**report, "anchor": x, "input": y, "bit": i+1,
                            "previous": [old[x], old[y]], "now_both": now[y],
                            "question": "Should this change cross the previous boundary?"}
        if lower_priority:
            return {**report, "status": "UNASSESSED", "subset_matches": len(lower_priority)}
    else:
        rules = patterns(anchors)
        if not rules:
            return {**report, "status": "UNKNOWN", "reason": "no supported pattern fits"}
        report["fits"] = sorted(rules)
        ambiguity = None
        for x in plan["inputs"]:
            if x in anchors:
                continue
            predictions = {k: f([anchors[c] for c in x]) for k, f in rules.items()}
            hypothesis = {**report, "input": x, "predictions": predictions, "observed": now[x]}
            if len(set(map(key, predictions.values()))) > 1:
                if ambiguity is None:
                    ambiguity = {**hypothesis, "question": "Which combination rule is intended?"}
            elif key(now[x]) != key(next(iter(predictions.values()))):
                return {**hypothesis, "question": "Is there an exception to the fitted rule?"}
        if ambiguity:
            return ambiguity
    return {**report, "status": "NO_DISTINCTION_FOUND"}


def inspect(root, checker, plan, timeout):
    import subprocess
    try:
        return analyze(plan, measure(root, checker, plan, timeout))
    except (ValueError, OSError, subprocess.TimeoutExpired, RecursionError) as exc:
        return {"status": "UNKNOWN", "reason": type(exc).__name__}
