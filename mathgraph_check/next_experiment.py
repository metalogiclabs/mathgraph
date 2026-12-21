"""Bounded synthesis of string equality obligations. Advisory only."""
import itertools
import json
import sys
import unicodedata

OPS = {
    "casefold": str.casefold,
    "lstrip": str.lstrip,
    "rstrip": str.rstrip,
    "strip": str.strip,
    "collapse": lambda s: " ".join(s.split()),
    "remove_spaces": lambda s: "".join(s.split()),
    "NFC": lambda s: unicodedata.normalize("NFC", s),
    "NFKC": lambda s: unicodedata.normalize("NFKC", s),
    "sorted": lambda s: "".join(sorted(s)),
}


def generate(strings):
    # Breadth-first synthesis. Equal signatures stay equal under every suffix.
    seen = {tuple(strings): "x"}
    frontier = list(seen)
    for _ in range(2):
        new = []
        for values in frontier:
            for name, op in OPS.items():
                result = tuple(map(op, values))
                if result not in seen:
                    seen[result] = f"{name}({seen[values]})"
                    new.append(result)
        frontier = new
    return seen


def suggest(data):
    if not isinstance(data, dict) or set(data) != {"values", "observations"}:
        raise ValueError("expected values and observations")
    values, rows = data["values"], data["observations"]
    if not isinstance(values, list) or not 2 <= len(values) <= 64 or not all(
        isinstance(x, str) and len(x) <= 128 for x in values
    ) or len(set(values)) != len(values):
        raise ValueError("need 2..64 distinct short strings")
    n = len(values)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 4096:
        raise ValueError("need independent observations")
    for row in rows:
        if not (isinstance(row, list) and len(row) == 3 and
                all(type(i) is int and 0 <= i < n for i in row[:2])
                and type(row[2]) is bool):
            raise ValueError("expected [index,index,boolean]")
    pairs = list(itertools.combinations(range(n), 2))
    rules = {}
    for vector, expr in generate(values).items():
        if all((vector[i] == vector[j]) == y for i, j, y in rows):
            signature = bytes(vector[i] == vector[j] for i, j in pairs)
            rules.setdefault(signature, expr)
    out = dict(authority="advisory", rules=list(rules.values()))
    if not rules:
        return dict(out, status="UNKNOWN")
    if len(rules) == 1:
        return dict(out, status="CANDIDATE")
    best = None
    for j, (a, b) in enumerate(pairs):
        votes = [bool(sig[j]) for sig in rules]
        k = sum(votes)
        if k in (0, len(rules)):
            continue
        score = (max(k, len(rules)-k), len(values[a])+len(values[b]), j)
        if best is None or score < best:
            best = score
            out.update(pair=[a,b], votes=votes, score=score)
    return dict(out, status="QUERY" if best else "UNKNOWN")


def main():
    try:
        raw = sys.stdin.buffer.read(262145)
        if len(raw) > 262144:
            raise ValueError("input too large")
        result = suggest(json.loads(raw))
    except (TypeError, ValueError, RecursionError) as exc:
        print(json.dumps(dict(authority="advisory", status="UNKNOWN", error=str(exc))))
        return 2
    print(json.dumps(result))
    return 2 if result["status"] == "UNKNOWN" else 0


if __name__ == "__main__":
    sys.exit(main())
