"""Exact active inquiry for small finite source models. No domain names here."""
from itertools import combinations


def discover(answers, outcomes):
    """Rows are surviving worlds. Columns are admissible Boolean experiments.
    Return a minimum fixed separating set relative to the receiver. Keep
    countermodels for every included question and the next balanced split.
    """
    if len(answers) != len(outcomes):
        raise ValueError("missing receiver labels")
    if not answers:
        return {"status": "inconsistent"}
    if len(set(map(len, answers))) != 1 or any(type(v) is not bool for r in answers for v in r):
        raise ValueError("expected rectangular Boolean matrix")
    if len(set(outcomes)) == 1:
        return {"status": "settled", "basis": []}
    # Normalize complementary questions by orientation against world 0.
    partitions = {}
    for j, col in enumerate(zip(*answers)):
        key = tuple(x != col[0] for x in col)
        if any(key):
            partitions.setdefault(key, []).append(j)
    columns = list(partitions)
    codes = [sum(int(c[i]) << j for j,c in enumerate(columns)) for i in range(len(answers))]
    constraints = {}
    for i,j in combinations(range(len(codes)),2):
        if outcomes[i] != outcomes[j]:
            diff = codes[i] ^ codes[j]
            if not diff:
                return {"status":"insufficient menu","pair":[i,j]}
            constraints.setdefault(diff,(i,j))
    # Mandatory columns and exhaustive residual hitting set.
    n = len(columns)
    forced = {j for j in range(n) if 1<<j in constraints}
    free = sorted(set(range(n))-forced)
    for cost in range(len(free)+1):
        for extra in combinations(free,cost):
            subset = sorted(forced.union(extra))
            mask = sum(1<<j for j in subset)
            if all(mask & d for d in constraints):
                basis = []
                for j in subset:
                    pair = next(pair for d,pair in constraints.items() if d & mask == 1<<j)
                    basis.append(dict(columns=partitions[columns[j]],pair=pair,
                                      mandatory=j in forced,yes=sum(r[partitions[columns[j]][0]] for r in answers)))
                best = min(range(len(basis)), key=lambda i:abs(len(answers)-2*basis[i]["yes"]))
                return dict(status="ask",basis=basis,next=best,worlds=len(answers),
                            classes=n,codes=codes)
    raise AssertionError("unreachable")
