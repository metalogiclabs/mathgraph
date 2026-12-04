"""Compare adopted dependency routes across two Git trees. Never execute the subject."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from .warrant_resolution import Claim, Receipt, Route, resolve_graph

MANIFEST = ".mathgraph/claim-dependencies.json"
SCOPE = "declared Git inputs"
RECHECK = "Recheck"
ALTERNATIVE = "Alternative route intact"
INTACT = "No declared impact"
UNKNOWN = "Unknown"


def git(*args):
    return subprocess.check_output(["git", "--literal-pathspecs", *args])


def unique_keys(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate declaration key")
    return result


def strings(values):
    if not isinstance(values, list) or not all(isinstance(x, str) and x for x in values):
        raise ValueError("expected a list of nonempty strings")
    if len(values) != len(set(values)):
        raise ValueError("duplicate route member")
    return tuple(sorted(values))


def validate_path(path):
    parts = path.removesuffix("/").split("/")
    if any(part in {"", ".", "..", ".git"} for part in parts) or not path.isprintable():
        raise ValueError("expected a literal repository-relative path")


def read_manifest(raw):
    data = json.loads(raw, object_pairs_hook=unique_keys)
    fields = {"version", "claims", "routes"}
    if not isinstance(data, dict) or type(data.get("version")) is not int:
        raise ValueError("unsupported dependency manifest")
    if data["version"] == 2:
        fields.add("python_imports")
    if data["version"] not in (1, 2) or set(data) != fields:
        raise ValueError("unsupported dependency manifest")
    labels = data["claims"]
    if not isinstance(labels, dict) or not labels or not isinstance(data["routes"], list):
        raise ValueError("expected named claims and a route list")
    for key, label in labels.items():
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}", key):
            raise ValueError("invalid claim identifier")
        if not isinstance(label, str) or not label.strip() or len(label) > 240:
            raise ValueError("expected a short claim label")
    routes = []
    for entry in data["routes"]:
        if (not isinstance(entry, dict) or not {"conclusion", "inputs"} <= entry.keys()
                or entry.keys() - {"conclusion", "inputs", "premises"}
                or not isinstance(entry["conclusion"], str)):
            raise ValueError("invalid route declaration")
        paths = strings(entry["inputs"])
        for path in paths:
            validate_path(path)
        routes.append(Route(entry["conclusion"], paths, strings(entry.get("premises", []))))
    imports = data.get("python_imports", {})
    paths = {p for route in routes for p in route.evidence}
    if not isinstance(imports, dict):
        raise ValueError("expected a mapping of import declarations")
    for key, spec in imports.items():
        if key not in paths or not isinstance(spec, dict) or set(spec) != {"module", "roots"}:
            raise ValueError("import must name a declared input, module and ordered roots")
        name, roots = spec["module"], spec["roots"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("expected a top-level Python module")
        if not strings(roots) or any(root.endswith("/") for root in roots):
            raise ValueError("expected ordered repository-relative source roots")
        for root in roots:
            validate_path(root)
        if key not in {f"{root}/{name}.py" for root in roots}:
            raise ValueError("import input must name a source file in its search roots")
    return labels, routes, imports


def read_routes(raw):
    labels, routes, _ = read_manifest(raw)
    return labels, routes


def entries(revision, paths):
    # Bound argv size and preserve arbitrary UTF-8 path names and file modes.
    physical = sorted({p.removesuffix("/") for p in paths})
    by_name = {}
    for start in range(0, len(physical), 100):
        batch = physical[start:start + 100]
        raw = git("ls-tree", "-t", "-z", revision, "--", *batch)
        for item in raw.split(b"\0"):
            if item:
                header, name = item.split(b"\t", 1)
                mode, _, oid = header.decode("ascii").split()
                decoded = os.fsdecode(name)
                if decoded in batch:
                    by_name[decoded] = (mode, oid)
    return {p: by_name[p.removesuffix("/")] for p in paths if p.removesuffix("/") in by_name}


def usable_base_input(path, entry):
    if entry is None:
        return False
    mode, oid = entry
    if not path.endswith("/"):
        return mode in ("100644", "100755", "160000")
    if mode != "040000":
        return False
    leaves = git("ls-tree", "-rz", oid).split(b"\0")
    return all(leaf.startswith((b"100644 ", b"100755 ")) for leaf in leaves if leaf)


def compare(base, proposed):
    base, proposed = (git("rev-parse", "--verify", "--end-of-options", x + "^{commit}").decode().strip()
                      for x in (base, proposed))
    baseline = entries(base, [MANIFEST]).get(MANIFEST)
    if baseline is None or baseline[0] not in ("100644", "100755"):
        raise ValueError("base has no adopted regular-file dependency manifest")
    labels, routes, imports = read_manifest(git("cat-file", "blob", baseline[1]))
    paths = sorted({path for route in routes for path in route.evidence})
    old, new = entries(base, paths), entries(proposed, paths)
    missing = {p for p in paths if not usable_base_input(p, old.get(p))}
    changed = {p for p in paths if old.get(p) != new.get(p)}
    root_changes = {}
    if imports:
        roots = sorted({root for spec in imports.values() for root in spec["roots"]})
        ancestors = sorted({str(p) for root in roots for p in Path(root).parents if p != Path(".")})
        previous, following = entries(base, roots + ancestors), entries(proposed, roots + ancestors)
        for name, spec in imports.items():
            moved = []
            for root in spec["roots"]:
                parents = [str(p) for p in Path(root).parents if p != Path(".")]
                if (root in previous and not usable_base_input(root + "/", previous[root])
                        or any(previous.get(p, ("040000",))[0] != "040000" for p in parents)):
                    missing.add(name)
                if previous.get(root) != following.get(root) or any(
                        previous.get(p, ("040000",))[0] != following.get(p, ("040000",))[0] for p in parents):
                    moved.append(root)
            if moved:
                changed.add(name)
                root_changes[name] = moved
    rows = classify_routes(labels, routes, paths, missing, changed)
    return dict(base=base, proposed=proposed, claims=rows, missing_base_inputs=sorted(missing),
                **({"changed_import_roots": root_changes} if root_changes else {}),
                changed_inputs={p: {"before": old.get(p), "after": new.get(p)} for p in sorted(changed)},
                declaration_changed=entries(proposed, [MANIFEST]).get(MANIFEST) != baseline)


def classify_routes(labels, routes, paths, missing, changed):
    """Return per-claim impact for an adopted graph and its withdrawn inputs."""
    claims = [Claim(key, "documentary", SCOPE) for key in labels]
    receipts = [Receipt(path, "documentary", SCOPE) for path in paths]
    before = resolve_graph(claims, routes, receipts, withdrawn=missing)
    after = resolve_graph(claims, routes, receipts, withdrawn=missing | changed)
    surviving = set(after.active_routes)
    rows = []
    for key in sorted(labels):
        lost = [r for r in before.active_routes if r.conclusion == key and r not in surviving]
        if before.states[key] == "UNKNOWN":
            status = UNKNOWN
        elif after.states[key] == "UNKNOWN":
            status = RECHECK
        else:
            status = ALTERNATIVE if lost else INTACT
        direct = {p for r in lost for p in r.evidence if p in changed}
        via = {p for r in lost for p in r.premises if after.states[p] == "UNKNOWN"}
        rows.append(dict(id=key, claim=labels[key], status=status, changed_inputs=sorted(direct),
                         via_claims=sorted(via),
                         intact_routes=[{"inputs": list(r.evidence), "premises": list(r.premises)}
                                        for r in after.active_routes if r.conclusion == key]))
    return rows


def cell(value):
    # Declarations are data. Escape Markdown syntax, mentions and HTML in check output.
    return "".join(c if c.isalnum() or c in " ./-_" else f"&#{ord(c)};" for c in value)


def markdown(report):
    rows = report["claims"]
    count = sum(row["status"] == RECHECK for row in rows)
    lines = [f"**{count} of {len(rows)} claims need rechecking.**", "",
             "| Claim | Impact | Reason |", "| --- | --- | --- |"]
    for row in sorted(rows, key=lambda r: ([RECHECK, UNKNOWN, ALTERNATIVE, INTACT].index(r["status"]), r["id"])):
        reasons = [cell(p) for p in row["changed_inputs"]]
        reasons.extend("via " + cell(p) for p in row["via_claims"])
        if row["status"] == UNKNOWN:
            reasons.append("No complete route at the base")
        lines.append(f"| {cell(row['claim'])} | {row['status']} | {', '.join(reasons) or 'Declared route intact'} |")
    if report["declaration_changed"]:
        lines.extend(["", "Declaration changed in this proposal. The table uses the adopted base declaration."])
    lines.extend(["", f"Base `{report['base']}` · compared tree at `{report['proposed']}`.",
                  "Scope: declared Git inputs. Behavioral checks are separate."])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("proposed")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = compare(args.base, args.proposed)
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(markdown(report))
