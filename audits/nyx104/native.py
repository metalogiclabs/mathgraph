"""Run the nine explicitly bounded serialization cases against a clean Nyx fork."""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("nyx_demo", ROOT / "examples/nyx_assurance_demo.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
CASES = ["all_axes_nonzero_two_rows", "fractional_utc_epoch", "fixed_earth_frame", "three_distinct_rows",
         "hundred_distinct_rows", "large_and_small_finite_components", "pre_unix_epoch",
         "filtered_last_row_of_mixed_frames", "unfiltered_mixed_frames_refused"]


def summarize(returncode, stdout):
    actual = re.findall(r"^test ([a-z_]+) \.\.\. (ok|FAILED)$", stdout, re.M)
    complete = len(actual) == len(CASES) and sorted(name for name, _ in actual) == sorted(CASES)
    summaries = re.findall(r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed;", stdout, re.M)
    passed = sum(s == "ok" for _, s in actual)
    failed = sum(s == "FAILED" for _, s in actual)
    consistent = summaries == [("FAILED" if failed else "ok", str(passed), str(failed))]
    status = ("PASS" if complete and consistent and returncode == 0 and failed == 0 else
              "FAIL" if complete and consistent and returncode == 101 and failed > 0 else "UNKNOWN")
    return status, complete, actual


def verify_artifacts(directory):
    report = json.loads((directory / "result.json").read_text())
    status, complete, actual = summarize(report["returncode"], (directory / "stdout.txt").read_text())
    if not complete or status == "UNKNOWN":
        raise ValueError("native receipt must contain the complete executed case roster")
    if (status != report["status"] or complete != report["complete"] or report["upstream"] != demo.FIXED
            or [{"name": name, "status": "PASS" if s == "ok" else "FAIL"} for name, s in actual] != report["cases"]):
        raise ValueError("native receipt disagrees with its execution")
    precision = json.loads((directory / "epoch-precision.json").read_text())
    rows = list(csv.DictReader((directory / "epoch-precision.tsv").read_text().splitlines(), delimiter="\t"))
    if (precision["returncode"] != 0 or len(rows) != 8 or
            [int(r["input_fraction_ns"]) for r in rows] != [0, 1, 789, 999, 1000, 1001, 123456789, 999999999]):
        raise ValueError("precision observation incomplete")
    if [int(r["delta_ns"]) for r in rows] != [r["delta_ns"] for r in precision["observations"]]:
        raise ValueError("precision receipt disagrees with native output")
    if any(int(r["delta_ns"]) != int(r["observed_fraction_ns"]) - int(r["input_fraction_ns"]) for r in rows):
        raise ValueError("precision delta contradicts the observed epochs")
    # This workflow qualifies a frozen observation, not a passing Nyx requirement.
    failed = [name for name, value in actual if value == "FAILED"]
    if (status != "FAIL" or failed != ["fractional_utc_epoch"] or precision["status"] != "OBSERVED_LOSS"
            or any(int(r["observed_fraction_ns"]) != (int(r["input_fraction_ns"]) // 1000) * 1000 for r in rows)):
        raise ValueError("frozen precision observation changed; retain and reassess the new evidence")
    return {"status": "OBSERVATIONS_CHECKED", "roundtrip_outcome": status,
            "executed_cases": len(actual), "precision_observations": len(rows),
            "mission_precision_requirement": "UNASSESSED"}


def run(root, out, lockfile):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root):
        raise ValueError("evidence must remain outside Nyx")
    out.mkdir(parents=True, exist_ok=False)
    demo.instrument(root, out)
    native = root / ".mathgraph/native"
    native.mkdir()
    shutil.copyfile(Path(__file__).with_name("roundtrip.rs"), native / "roundtrip.rs")
    (native / "Cargo.toml").write_text('''[package]
name = "mathgraph-nyx-audit"
version = "0.1.0"
edition = "2024"
license = "AGPL-3.0-or-later"
[workspace]
[dependencies]
nyx-space = { path = "../../nyx-core", default-features = false }
anise = { version = "0.10.6", features = ["analysis"] }
rstest = "0.26.1"
[[test]]
name = "roundtrip"
path = "roundtrip.rs"
[profile.dev]
debug = 0
incremental = false
[profile.test]
debug = 0
incremental = false
''')
    (native / "Cargo.lock").write_text(lockfile.read_text().replace('name = "mathgraph-nyx-coverage"', 'name = "mathgraph-nyx-audit"'))
    shutil.copyfile(native / "Cargo.lock", out / "Cargo.lock")
    revision = demo.commit(root, "Qualify nine finite frame, epoch and coordinate round trips")
    command = ["cargo", "test", "--locked", "--manifest-path", str(native / "Cargo.toml"), "--test", "roundtrip",
               "--", "--test-threads=1", "--nocapture"]
    result = subprocess.run(command, cwd=out, capture_output=True, text=True, timeout=900)
    (out / "stdout.txt").write_text(result.stdout)
    (out / "stderr.txt").write_text(result.stderr)
    status, complete, actual = summarize(result.returncode, result.stdout)
    report = {"status": status, "upstream": demo.FIXED, "consumer_commit": revision, "command": command,
              "returncode": result.returncode, "cases": [{"name": name, "status": "PASS" if s == "ok" else "FAIL"} for name, s in actual],
              "expected_cases": CASES, "complete": complete, "probe_sha256": hashlib.sha256((native / "roundtrip.rs").read_bytes()).hexdigest(),
              "lock_sha256": hashlib.sha256((native / "Cargo.lock").read_bytes()).hexdigest(),
              "boundary": "Nine selected native serialization cases; actual frames, epochs and Cartesian components. No propagated physics, mass/attitude coverage, nonfinite-input policy, all-input proof or mission claim. Recorded nonpremium sequence configuration shim."}
    (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    shutil.copyfile(Path(__file__).with_name("epoch_precision.rs"), native / "epoch_precision.rs")
    manifest = native / "Cargo.toml"
    manifest.write_text(manifest.read_text() + '\n[[bin]]\nname = "epoch_precision"\npath = "epoch_precision.rs"\n')
    characterized_revision = demo.commit(root, "Observe fractional epoch precision without selecting a mission tolerance")
    precision_command = ["cargo", "run", "--locked", "--quiet", "--manifest-path", str(manifest), "--bin", "epoch_precision"]
    precision = subprocess.run(precision_command, cwd=out, capture_output=True, text=True, timeout=900)
    (out / "epoch-precision.tsv").write_text(precision.stdout)
    (out / "epoch-precision.stderr").write_text(precision.stderr)
    observations = []
    if precision.returncode == 0:
        for row in csv.DictReader(precision.stdout.splitlines(), delimiter="\t"):
            observations.append({**row, **{key: int(row[key]) for key in ("input_fraction_ns", "observed_fraction_ns", "delta_ns")}})
    expected_ns = [0, 1, 789, 999, 1000, 1001, 123456789, 999999999]
    precision_complete = [r["input_fraction_ns"] for r in observations] == expected_ns
    precision_consistent = all(r["delta_ns"] == r["observed_fraction_ns"] - r["input_fraction_ns"] for r in observations)
    precision_report = {"status": "OBSERVED_LOSS" if precision_complete and precision_consistent and any(r["delta_ns"] != 0 for r in observations) else "UNKNOWN",
        "returncode": precision.returncode, "consumer_commit": characterized_revision, "command": precision_command,
        "observations": observations, "complete": precision_complete, "required_mission_tolerance": "UNASSESSED",
        "boundary": "Eight observed input fractions; no general rounding theorem or authorized mission precision requirement."}
    (out / "epoch-precision.json").write_text(json.dumps(precision_report, indent=2) + "\n")
    demo.git(root, "bundle", "create", str(out / "consumer.bundle"), "HEAD", "^" + demo.FIXED)
    demo.git(root, "bundle", "verify", str(out / "consumer.bundle"))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--lockfile", type=Path)
    parser.add_argument("--verify-dir", type=Path)
    a = parser.parse_args()
    if a.verify_dir:
        print(json.dumps(verify_artifacts(a.verify_dir), indent=2))
    else:
        if not all((a.root, a.out, a.lockfile)):
            parser.error("--root, --out and --lockfile are required for a native run")
        print(json.dumps(run(a.root, a.out, a.lockfile), indent=2))
