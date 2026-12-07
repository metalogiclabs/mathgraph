#!/usr/bin/env python3
"""Experiment-only native Lean adapter for existing MathGraph adopted checks.

This supplies the fixed contract and replay; MathGraph supplies admission,
dependency maintenance, verdict handling and history. No NL inference is used.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit(text, declaration):
    line = next((line for line in text.splitlines() if declaration in line and
                 ("depends on axioms" in line or "does not depend on any axioms" in line)), "")
    if "does not depend on any axioms" in line:
        return {"okay": True, "axioms": []}
    match = re.search(r"depends on axioms:\s*\[([^\]]*)\]", line)
    if not match:
        return {"okay": False, "reason": "missing named axiom report"}
    axioms = [x.strip() for x in match.group(1).split(",") if x.strip()]
    return {"okay": set(axioms).issubset(ALLOWED_AXIOMS), "axioms": axioms}


def probe(root, kind, *, counterexample=False):
    root = Path(root)
    runtime = json.loads((root / "lean-runtime.json").read_text())
    lean = Path(runtime["executable"])
    if sha256(lean) != runtime["sha256"]:
        raise ValueError("Lean binary identity changed")
    steps = []
    with tempfile.TemporaryDirectory(prefix="mathgraph-guarantee-native-") as work:
        work = Path(work)
        for name in ("Subject.lean", "Contract.lean", "Bridge.lean", "Independent.lean"):
            shutil.copyfile(root / name, work / name)
        env = dict(os.environ, LEAN_PATH=str(work))

        def compile(name, declaration=None):
            command = [str(lean), "-DwarningAsError=true", "-o", name + ".olean", name + ".lean"]
            completed = subprocess.run(command, cwd=work, env=env, text=True,
                                       capture_output=True, timeout=30)
            row = {"file": name + ".lean", "returncode": completed.returncode,
                   "stdout": completed.stdout, "stderr": completed.stderr}
            if completed.returncode == 0 and declaration:
                row["audit"] = audit(completed.stdout, declaration)
            steps.append(row)
            return completed.returncode == 0 and (declaration is None or row["audit"]["okay"])

        if kind == "independent-arithmetic":
            okay = compile("Independent", "independentArithmetic")
            return {"okay": okay, "expected": True, "observed": okay, "steps": steps}
        valid = compile("Subject", "Subject.candidateGuarantee")
        if kind == "candidate-proof":
            return {"okay": valid, "expected": True, "observed": valid, "steps": steps}
        if not valid:
            raise ValueError("candidate proof unavailable")
        if kind == "guarantee-evidence":
            okay = compile("Contract") and compile("Bridge", "requirementBridge")
            return {"okay": okay, "expected": True, "observed": okay, "steps": steps,
                    "meaning": "whether the exported proof establishes the frozen full-domain contract"}
        if kind == "zero-preserved":
            (work / "Observe.lean").write_text("import Subject\n#eval Subject.transform 0\n")
            okay = compile("Observe")
            if not okay:
                raise ValueError("native observation unavailable")
            value = json.loads(steps[-1]["stdout"].strip())
            result = {"okay": value == 0, "expected": 0, "observed": value,
                      "case": {"input": 0}, "steps": steps}
            if counterexample:
                shutil.copyfile(root / "Counterexample.lean", work / "Counterexample.lean")
                if not compile("Contract"):
                    raise ValueError("source contract unavailable")
                result["counterexample_checked"] = compile("Counterexample", "sourceRequirementRefuted")
                if result["counterexample_checked"]:
                    result["counterexample_axioms"] = steps[-1]["audit"]["axioms"]
            return result
        raise ValueError("unknown claim " + kind)


def main():
    try:
        result = probe(Path.cwd(), sys.argv[1])
        output = {key: result[key] for key in ("expected", "observed", "case") if key in result}
        print(json.dumps(output, sort_keys=True))
        if not result["okay"]:
            print(json.dumps({"claim": sys.argv[1], "native_steps": result["steps"]}), file=sys.stderr)
        return 0 if result["okay"] else 1
    except Exception as error:
        print(type(error).__name__ + ": " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
