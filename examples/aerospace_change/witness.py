"""Scalar oracle plus fresh native execution; build and coverage gaps stay UNKNOWN."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import uuid


def assess(document, contract, variant):
    wanted = [row["id"] for row in contract["fixtures"]]
    rows = document.get("matrices", [])
    if (document.get("variant") != variant or len(rows) != len(wanted)
            or [row.get("id") for row in rows] != wanted):
        raise ValueError("native cases do not exactly cover the frozen fixtures")
    tolerance = contract["tolerance_absolute"]
    findings = []
    for row in rows:
        matrix = row.get("matrix")
        if (not isinstance(matrix, list) or len(matrix) != 3
                or any(not isinstance(r, list) or len(r) != 3 for r in matrix)
                or any(type(x) not in (int, float) or not math.isfinite(x) for r in matrix for x in r)):
            raise ValueError("missing or nonfinite native matrix")
        a, b, c = matrix
        det = (a[0] * (b[1]*c[2] - b[2]*c[1])
               - a[1] * (b[0]*c[2] - b[2]*c[0])
               + a[2] * (b[0]*c[1] - b[1]*c[0]))
        gram_error = max(abs(sum(matrix[k][i]*matrix[k][j] for k in range(3)) - (i == j))
                         for i in range(3) for j in range(3))
        findings.append({"id": row["id"], "determinant": det, "gram_error": gram_error,
                         "orthonormal": gram_error <= tolerance,
                         "right_handed": abs(det - 1) <= tolerance})
    passed = sum(row["orthonormal"] and row["right_handed"] for row in findings)
    return {"expected": {"proper_rotations": len(wanted)}, "observed": {"proper_rotations": passed},
            "case": {"variant": variant, "fixture_ids": wanted}, "diagnostics": findings}


def main(variant):
    root = Path.cwd()
    work = Path(__file__).resolve().parent
    command = ["cargo", "run", "--locked", "--quiet", "--manifest-path",
               str(root / ".mathgraph/native/Cargo.toml"), "--",
               str(root / ".mathgraph/contract.json"), variant]
    receipt = {"variant": variant, "command": command,
               "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()}
    try:
        receipt["inputs_sha256"] = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in (".mathgraph/contract.json", ".mathgraph/native/main.rs", ".mathgraph/native/Cargo.lock")}
        toolchain = json.loads((root / ".mathgraph/toolchain.json").read_text())
        if any(subprocess.check_output([tool, "--version", "--verbose"], text=True) != version
               for tool, version in toolchain.items()):
            raise ValueError("toolchain differs from the recorded execution condition")
        native = subprocess.run(command, cwd=work, capture_output=True, text=True, timeout=600)
        receipt.update(returncode=native.returncode, stdout=native.stdout, stderr=native.stderr)
        if native.returncode != 0:
            raise ValueError("native execution did not complete successfully")
        executable = Path(os.environ["CARGO_TARGET_DIR"]) / "debug/mathgraph-anise-probe"
        receipt["executable_sha256"] = hashlib.sha256(executable.read_bytes()).hexdigest()
        result = assess(json.loads(native.stdout), json.loads((root / ".mathgraph/contract.json").read_text()), variant)
        receipt["diagnostics"] = result.pop("diagnostics")
        status = "PASS" if result["expected"] == result["observed"] else "FAIL"
        receipt.update(status=status, result=result)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        receipt.update(status="UNKNOWN", error=str(error))
    logs = work / "native-logs"
    logs.mkdir(exist_ok=True)
    (logs / (variant + "-" + uuid.uuid4().hex + ".json")).write_text(json.dumps(receipt, indent=2) + "\n")
    if receipt["status"] == "UNKNOWN":
        print(receipt["error"], file=sys.stderr)
        return 2
    print(json.dumps(receipt["result"]))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
