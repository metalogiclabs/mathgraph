"""Compile an operator-reviewed finite change relation to ordinary casebook checks."""

import json
from itertools import product

from . import casebook


def key(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def boundary(positives, permitted, baseline):
    """Return one-bit neighbours requiring preservation under the supplied authority."""
    probes = {}
    for word in sorted(positives):
        require(word and set(word) <= {"0", "1"}, "expected binary input")
        for i, bit in enumerate(word):
            other = word[:i] + str(1 - int(bit)) + word[i + 1:]
            if other not in probes and permitted(other) is False:
                probes[other] = baseline(other)
    return probes


def compile_scope(raw, task):
    doc = casebook.parse(raw)
    require(isinstance(doc, dict) and set(doc) == {
        "version", "authority", "domain", "baseline", "changes", "context"
    } and type(doc["version"]) is int and doc["version"] == 1, "invalid scope contract")
    source = doc["authority"]
    require(isinstance(source, str) and 0 < len(source.strip()) <= 240, "missing reviewed authority")
    domain = doc["domain"]
    require(isinstance(domain, dict) and len(domain) == 1, "declare bits or cases")
    if "bits" in domain:
        width = domain["bits"]
        require(type(width) is int and 1 <= width <= 14, "expected 1 to 14 bits")
        inputs = {"".join(x): "".join(x) for x in product("01", repeat=width)}
        extent = "all declared bit strings"
    else:
        inputs = domain.get("cases")
        require(isinstance(inputs, dict) and 0 < len(inputs) <= 16384
                and all(k.strip() for k in inputs), "expected named cases")
        require(len(set(map(key, inputs.values()))) == len(inputs), "duplicate input")
        extent = "listed inputs only"
    base, changes = doc["baseline"], doc["changes"]
    require(isinstance(base, dict) and base.keys() == inputs.keys(), "incomplete baseline")
    require(isinstance(changes, dict) and 0 < len(changes) < len(base)
            and changes.keys() <= base.keys(), "require both regions within domain")
    require(all(key(base[k]) != key(v) for k, v in changes.items()), "vacuous change")
    require(len(task["claims"]) == 2, "use one claim per role")
    context = doc["context"]
    require(isinstance(context, dict) and context.keys() == task["claims"].keys()
            and all(isinstance(v, str) and 0 < len(v.strip()) <= 300 for v in context.values()),
            "supply a short reviewed context for each claim")
    claims = {cid: {} for cid in task["claims"]}
    roles = {v["role"]: k for k, v in task["claims"].items()}
    original = {}
    for name, value in inputs.items():
        cid = roles["achieve" if name in changes else "preserve"]
        claims[cid][name] = {"input": value, "expected": changes.get(name, base[name])}
        if name in changes:
            original[name] = {"input": value, "expected": base[name]}
    return claims, (roles["achieve"], original), {
        "extent": extent, "authority": source, "context": context,
        "counts": {k: len(v) for k, v in claims.items()},
    }


def review(scope, summary, outcomes, reasons):
    """Expose only context relevant to the first unresolved obligation."""
    summary["verification"] = {k: scope[k] for k in ("extent", "authority", "counts")}
    cid = summary.get("claim")
    if not cid or summary["status"] == "UNKNOWN":
        return
    reason = reasons.get(cid, {})
    summary["reviewed_context"] = scope["context"][cid]
    summary["dependencies"] = {k: reason.get(k, [])[:5] for k in ("changed_inputs", "via_claims")}
    failures = outcomes[cid].get("casebook", {}).get("failures", {})
    if failures:
        name = min(failures, key=lambda k: (len(key(failures[k]["input"])), k))
        summary["counterexample"] = key(failures[name])[:500]


def transitions(previous, current):
    """Compare consecutive observed verdicts, without reusing the earlier warrant."""
    old = previous.get("results", {})
    changes = {}
    for name, row in current["results"].items():
        if name not in old:
            continue
        before, after = old[name]["status"], row["status"]
        if before == after:
            continue
        label = "withdrawn" if before == "PASS" else "now_passing" if after == "PASS" else "changed"
        changes.setdefault(label, []).append(name)
    return changes
