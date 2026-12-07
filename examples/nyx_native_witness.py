"""Fresh, narrowly classified Rust witnesses for the pinned Nyx assurance demo.

Copied verbatim into the external state directory so the adopted checker hash
covers all its executable logic. Run from the instrumented Nyx checkout.
"""
import hashlib
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path


TESTS = {
    "homogeneous": "uniform_frame_round_trip_preserves_frames_and_coordinates",
    "mixed": "mixed_frames_must_be_preserved_or_explicitly_rejected",
    "filtered": "filtered_export_uses_the_frame_of_the_selected_rows",
}
STRICT_TEST = "mixed_frames_must_be_explicitly_rejected"


def classify(name, returncode, stdout):
    """Compile errors, zero selected tests and inconsistent exits stay UNKNOWN."""
    selected = re.findall(r"^test " + re.escape(name) + r" \.\.\. (ok|FAILED)$", stdout, re.M)
    if selected == ["ok"] and returncode == 0 and re.search(
        r"^test result: ok\. 1 passed; 0 failed;", stdout, re.M
    ):
        return "PASS"
    if selected == ["FAILED"] and returncode == 101 and re.search(
        r"^test result: FAILED\. 0 passed; 1 failed;", stdout, re.M
    ):
        return "FAIL"
    return "UNKNOWN"


def main(claim):
    policy = json.loads(Path(".mathgraph/nyx-policy.json").read_text())
    name = STRICT_TEST if claim == "mixed" and policy["mixed"] == "reject" else TESTS[claim]
    case_path = f".mathgraph/nyx-cases/{claim}.json"
    if json.loads(Path(case_path).read_text()) != {"test": name}:
        print("Selected witness does not match the declared case", file=sys.stderr)
        return 2
    command = ["cargo", "test", "--locked", "--no-default-features", "--package", "nyx-space",
               "--test", "parquet_frame_fidelity", name, "--", "--exact", "--nocapture"]
    logs = Path(__file__).resolve().parent / "native-logs"
    logs.mkdir(exist_ok=True)
    record = {"claim": claim, "test": name, "command": command}
    try:
        record["source_commit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        record["inputs_sha256"] = {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in (
            "nyx-core/src/md/trajectory/traj.rs", "nyx-core/tests/parquet_frame_fidelity.rs", "Cargo.lock", case_path)}
        result = subprocess.run(command, capture_output=True, text=True, timeout=1500)
        record.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        status = classify(name, result.returncode, result.stdout)
    except (OSError, subprocess.SubprocessError) as error:
        record["error"] = str(error)
        status = "UNKNOWN"
    record["status"] = status
    (logs / (claim + "-" + uuid.uuid4().hex + ".json")).write_text(json.dumps(record, indent=2) + "\n")
    if status == "UNKNOWN":
        print("Native test execution was not conclusive; inspect native-logs", file=sys.stderr)
        return 2
    print(json.dumps({"expected": "PASS", "observed": status, "case": name}))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
