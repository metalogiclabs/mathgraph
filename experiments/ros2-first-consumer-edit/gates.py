"""Run native gates before the editor, with a same-observation comparison available."""

import json
import os
import shlex
import subprocess
import sys

from mathgraph_check import casebook


def read_json(command, root):
    p = subprocess.run(
        command, cwd=root, text=True, capture_output=True, timeout=60, check=False
    )
    if p.returncode:
        raise RuntimeError(p.stderr[-500:])
    return json.loads(p.stdout)


def evaluate(root, arm, equal=False):
    ordinary = read_json([sys.executable, "test_public.py"], root)
    report = {"ordinary": ordinary}
    details = {}
    evidence = arm == "mathgraph" or equal
    if evidence:
        proposed = read_json([sys.executable, "discover.py"], root)
        if not proposed:
            raise RuntimeError("UNKNOWN: no callable receiver selected")
        if arm == "mathgraph":
            claims = {
                name: {"input": name, "expected": v["expected"]}
                for name, v in proposed.items()
            }
            native = casebook.observe(
                root, root / "observe", "consumer-reuse", claims, 60
            )
            if native["status"] not in ("FAIL", "PASS"):
                raise RuntimeError(native)
            details = native
            assert set(native["failures"]) == {
                n for n, v in proposed.items() if v["actual"] != v["expected"]
            }
        report["observations"] = proposed
    if arm == "apatch":
        spec = root / "docs/specs/SPEC-READ.md"
        initial = spec.read_bytes()
        if equal:
            spec.write_text(
                "# SPEC-READ\n\n## R1 Reusable consumer configuration\nverify: "
                + shlex.join([sys.executable, "match.py"])
                + "\n"
            )
        try:
            p = subprocess.run(
                [
                    os.environ["APATCH_BIN"],
                    "conformance",
                    "gate",
                    "--live",
                    "--blocking",
                    "--json",
                    "--target-dir",
                    str(root),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
            raw = json.loads(p.stdout)
            assert raw["verified_live"] == 1
            assert p.returncode == (
                1
                if equal
                and any(v["actual"] != v["expected"] for v in proposed.values())
                else 0
            )
            assert raw["contract_holds"] == (p.returncode == 0)
            details = {
                "contract_holds": raw["contract_holds"],
                "exit": p.returncode,
                "verified_live": raw["verified_live"],
            }
        finally:
            spec.write_bytes(initial)
    if arm == "ordinary" and equal:
        p = subprocess.run(
            [sys.executable, "match.py"], cwd=root, check=False, timeout=60
        )
        details = {"exit": p.returncode}
    return report, details


def install(root):
    for sub in (".apatch/specs", "docs/specs"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    (root / ".apatch/specs/SPEC-READ.json").write_text(
        json.dumps({"id": "SPEC-READ", "source_path": "docs/specs/SPEC-READ.md"})
    )
    (root / ".apatch/conformance.json").write_text(
        json.dumps(
            {
                "enabled": True,
                "mode": "blocking",
                "live_verify": True,
                "contract": {"specs": ["SPEC-READ"]},
            }
        )
    )
    (root / "docs/specs/SPEC-READ.md").write_text(
        "# SPEC-READ\n\n## R1 The enrolled range and filtering tests pass\nverify: "
        + shlex.join([sys.executable, "test_public.py"])
        + "\n"
    )
    (root / "observe").write_text(
        "#!/bin/sh\nexec " + shlex.join([sys.executable, "discover.py"]) + """ "$@"\n"""
    )
    (root / "observe").chmod(0o755)
    (root / "match.py").write_text(
        "from discover import observe\nr=observe()\nraise SystemExit(2 if not r else int(any(v['expected']!=v['actual'] for v in r.values())))\n"
    )
