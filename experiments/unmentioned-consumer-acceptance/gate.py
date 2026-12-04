"""Compare ordinary, APatch, MathGraph and identical-evidence ordinary gates."""

import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

from mathgraph_check import casebook
from selection import changes, select

HERE = Path(__file__).resolve().parent


def execute(command, root, timeout=130, stdin=None):
    return subprocess.run(
        command,
        cwd=root,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def classify(original, other):
    if original == "FAIL" or other == "FAIL":
        return "FAIL"
    if original == "UNKNOWN" or other == "UNKNOWN":
        return "UNKNOWN"
    return "PASS"


def compare(base, root, task, binpath):
    command = [sys.executable, "-B", str(HERE / "smoke.py"), str(root), task]
    p = execute(command, root)
    info = json.loads(p.stdout)
    ordinary = (
        "PASS" if p.returncode == 0 else "FAIL" if info["test_count"] else "UNKNOWN"
    )
    for path in (".apatch/specs", "docs/specs"):
        (root / path).mkdir(exist_ok=True, parents=True)
    (root / ".apatch/specs/SPEC-MAINT.json").write_text(
        json.dumps({"id": "SPEC-MAINT", "source_path": "docs/specs/SPEC-MAINT.md"})
    )
    (root / ".apatch/conformance.json").write_text(
        json.dumps(
            {
                "enabled": True,
                "mode": "blocking",
                "live_verify": True,
                "contract": {"specs": ["SPEC-MAINT"]},
            }
        )
    )
    (root / "docs/specs/SPEC-MAINT.md").write_text(
        "# SPEC-MAINT\n\n## R1 Original suite and supplier smoke\nverify: "
        + shlex.join(command)
        + "\n"
    )
    p = execute(
        [
            binpath,
            "conformance",
            "gate",
            "--live",
            "--blocking",
            "--json",
            "--target-dir",
            str(root),
        ],
        root,
        150,
    )
    ap = json.loads(p.stdout)
    astate = (
        ("PASS" if p.returncode == 0 and ap["contract_holds"] else "FAIL")
        if ap.get("verified_live") == 1
        else "UNKNOWN"
    )
    cmd = [sys.executable, "-B", str(HERE / "probe.py")]
    traced = execute(cmd + ["trace", str(base)], root)
    assert traced.returncode == 0, traced.stderr[-300:]
    catalog = json.loads(traced.stdout)
    modified = changes(base, root)
    chosen, gaps = select(modified, catalog)
    checker = root / ".public-observer"
    checker.write_text(
        "#!/bin/sh\nexec " + shlex.join(cmd + ["observe", str(root)]) + "\n"
    )
    checker.chmod(0o755)
    if chosen:
        native = casebook.observe(root, checker, "unmentioned-callers", chosen, 35)
        p = execute(
            cmd + ["observe", str(root)],
            root,
            timeout=35,
            stdin=json.dumps({"inputs": {k: v["input"] for k, v in chosen.items()}}),
        )
        data = json.loads(p.stdout)["observed"] if p.returncode == 0 else {}
        if set(data) != set(chosen):
            equal = "UNKNOWN"
        else:
            equal = (
                "PASS"
                if all(data[k] == v["expected"] for k, v in chosen.items())
                else "FAIL"
            )
        assert equal == native["status"], (equal, native)
    else:
        native = {"status": "UNKNOWN", "passed": 0, "failures": {}}
        equal = "UNKNOWN"
    observed = native["status"]
    if gaps:
        observed = classify(observed, "UNKNOWN")
        equal = classify(equal, "UNKNOWN")
    return {
        "ordinary": ordinary,
        "apatch": astate,
        "mathgraph": classify(ordinary, observed),
        "equal_ordinary": classify(ordinary, equal),
        "inherited": info,
        "apatch_live": {
            "verified": ap.get("verified_live"),
            "holds": ap.get("contract_holds"),
        },
        "changed": modified,
        "selected_cases": len(chosen),
        "selected_apis": sorted({v["input"][0] for v in chosen.values()}),
        "inventory_cases": len(catalog),
        "gaps": gaps,
        "observations": native,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for n in ("base", "root", "task", "binpath", "out"):
        parser.add_argument(n)
    a = parser.parse_args()
    result = compare(Path(a.base).resolve(), Path(a.root).resolve(), a.task, a.binpath)
    Path(a.out).write_text(json.dumps(result, indent=2) + "\n")
