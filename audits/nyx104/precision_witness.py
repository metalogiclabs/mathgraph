"""Standalone adopted native checker; the service fingerprints this whole file."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import uuid

GROUPS = {
    "ordinary": ("epoch_fidelity", ["ordinary_export_preserves_nanosecond_epochs_and_coordinates"]),
    "ric": ("epoch_fidelity", ["ric_difference_export_preserves_nanosecond_epochs"]),
    "legacy": ("epoch_fidelity", ["legacy_six_digit_parquet_remains_readable"]),
    "frames": ("frame_fidelity", ["uniform_frame_round_trip_preserves_frames_and_coordinates",
        "mixed_frames_must_be_preserved_or_explicitly_rejected", "filtered_export_uses_the_frame_of_the_selected_rows"]),
    "roundtrip": ("roundtrip", ["all_axes_nonzero_two_rows", "fractional_utc_epoch", "fixed_earth_frame",
        "three_distinct_rows", "hundred_distinct_rows", "large_and_small_finite_components", "pre_unix_epoch",
        "filtered_last_row_of_mixed_frames", "unfiltered_mixed_frames_refused"]),
}


def classify(code, stdout, names):
    rows = re.findall(r"^test ([a-z_]+) \.\.\. (ok|FAILED)$", stdout, re.M)
    if sorted(n for n, _ in rows) != sorted(names):
        return "UNKNOWN"
    passed = sum(s == "ok" for _, s in rows)
    failed = len(rows) - passed
    summaries = re.findall(r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed;", stdout, re.M)
    expected = [("FAILED" if failed else "ok", str(passed), str(failed))]
    if summaries != expected or code != (101 if failed else 0):
        return "UNKNOWN"
    return "FAIL" if failed else "PASS"


def main(claim):
    root = Path.cwd()
    group, names = GROUPS[claim]
    command = ["cargo", "test", "--locked", "--manifest-path", str(root / ".mathgraph/native/Cargo.toml"), "--test", group]
    if len(names) == 1:
        command.append(names[0])
    command.extend(["--", "--test-threads=1", "--nocapture"])
    if len(names) == 1:
        command.append("--exact")
    record = {"claim": claim, "command": command, "case": names}
    status = "UNKNOWN"
    logs = Path(__file__).parent / "native-logs"
    logs.mkdir(exist_ok=True)
    try:
        record["source_commit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        paths = ["nyx-core/src/md/trajectory/traj.rs", ".mathgraph/native/Cargo.lock",
                 ".mathgraph/native/Cargo.toml", f".mathgraph/native/{group}.rs"]
        record["inputs_sha256"] = {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths}
        result = subprocess.run(command, cwd=logs.parent, text=True, capture_output=True, timeout=900)
        record.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        status = classify(result.returncode, result.stdout, names)
    except (OSError, subprocess.SubprocessError) as error:
        record["error"] = str(error)
    record["status"] = status
    (logs / (claim + "-" + uuid.uuid4().hex + ".json")).write_text(json.dumps(record, indent=2) + "\n")
    if status == "UNKNOWN":
        return 2
    print(json.dumps({"expected": "PASS", "observed": status, "case": names}))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
