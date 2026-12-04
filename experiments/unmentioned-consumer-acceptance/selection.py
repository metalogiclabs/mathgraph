"""Choose consumer observations from baseline execution traces and the source diff."""

import ast


def definitions(path):
    if not path.exists():
        return {}, []
    module = ast.parse(path.read_text())
    symbols = {}
    outer = []
    for node in module.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols[node.name] = ast.dump(node)
        else:
            outer.append(ast.dump(node))
    return symbols, outer


def changes(parent, candidate):
    def paths(root):
        return {p.relative_to(root) for p in (root / "more_itertools").rglob("*.py")}

    changed = set()
    for p in paths(parent) | paths(candidate):
        a, b = parent / p, candidate / p
        if a.exists() and b.exists() and a.read_bytes() == b.read_bytes():
            continue
        left, outer = definitions(a)
        right, new_outer = definitions(b)
        for name in left.keys() | right.keys():
            if left.get(name) != right.get(name):
                changed.add(p.as_posix() + ":" + name)
        if outer != new_outer:
            changed.add(p.as_posix() + ":*")
    return sorted(changed)


def select(symbols, catalog):
    selected = {}
    seen = set()
    for key, v in catalog.items():
        visits = set(v["visited"])
        visits.update(x.rsplit(":", 1)[0] + ":*" for x in v["visited"])
        hit = visits.intersection(symbols)
        if hit:
            seen.update(hit)
            selected[key] = {"input": v["input"], "expected": v["expected"]}
    return selected, sorted(set(symbols) - seen)
