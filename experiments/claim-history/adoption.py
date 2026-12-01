"""One supported claim profile. A Git change to its declaration proposes adoption."""
import argparse
import json
from pathlib import Path
import os
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CLAIM_PATH = Path(".mathgraph/claims/numeric-range.json")
PIN = Path(".mathgraph/more-itertools.rev")
BRANCH = "pilot/adopt-claim"
REPO = "metalogiclabs/mathgraph"
SUBJECT = "more-itertools/more-itertools"
CLAIM = json.loads(Path(__file__).with_name("candidate.json").read_bytes())
EXPECTED = {"equality": True, "lookup": "found", "small_control": "found", "builtin_control": "found"}


def state(directory):
    path = directory / CLAIM_PATH
    if path.resolve() != path.absolute():
        return "changed"
    if not path.exists():
        return "absent"
    if not path.is_file() or path.stat().st_size > 4096:
        return "changed"
    try:
        return "supported" if json.loads(path.read_text()) == CLAIM else "changed"
    except (ValueError, UnicodeError):
        return "changed"


def classify(observed):
    if not isinstance(observed, dict) or observed.keys() != EXPECTED.keys():
        return "UNKNOWN"
    if any(observed[k] != "found" for k in ("small_control", "builtin_control")):
        return "UNKNOWN"
    if type(observed["equality"]) != bool and observed["equality"] != "OverflowError":
        return "UNKNOWN"
    if observed["lookup"] not in ("found", "OverflowError"):
        return "UNKNOWN"
    return "PASS" if observed == EXPECTED else "FAIL"


def plan(base, head):
    previous, proposed = state(base), state(head)
    if previous == "supported":
        return "ADOPTED" if proposed == previous else "ADOPTED / declaration change proposed"
    if previous == "absent" and proposed == "supported":
        return "PROPOSED"
    return "AVAILABLE" if previous == proposed == "absent" else "UNSUPPORTED"


def report(base, head, subject_dir):
    adoption = plan(base, head)
    result = {"adoption": adoption, "outcome": "UNKNOWN", "subject": None, "observed": None}
    if adoption in ("AVAILABLE", "UNSUPPORTED"):
        return result
    try:
        pin = head / PIN
        if pin.resolve() != pin.absolute() or not pin.is_file() or pin.stat().st_size > 128:
            return result
        if not (subject_dir / ".git").exists():
            return result
        sha = pin.read_text().strip()
        actual = subprocess.check_output(["git", "-C", subject_dir, "rev-parse", "HEAD"], text=True).strip()
        if not re.fullmatch("[0-9a-f]{40}", sha) or sha != actual or sys.maxsize != 2**63 - 1:
            return result
        result["subject"] = sha
        # The frozen caller lives in the trusted controller. Import the pinned checkout only.
        script = "import sys;sys.path.insert(0,sys.argv[1]);" + (ROOT / "experiments/claim-history/probe.py").read_text()
        command = [sys.executable, "-I", "-S", "-c", script, str(subject_dir.resolve())]
        if os.environ.get("PILOT_PROBE_IMAGE"):
            command = ["docker", "run", "--rm", "--network=none", "--read-only",
                       "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
                       "--memory=256m", "--pids-limit=32", "-v", f"{subject_dir.resolve()}:/subject:ro",
                       os.environ["PILOT_PROBE_IMAGE"], "python", "-I", "-S", "-c", script, "/subject"]
        output = subprocess.check_output(command, timeout=30, text=True)
        observed = json.loads(output)
        result["outcome"] = classify(observed)
        if result["outcome"] != "UNKNOWN":
            result["observed"] = observed
    except (ValueError, OSError, subprocess.SubprocessError):
        pass
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("head", type=Path)
    parser.add_argument("subject", type=Path)
    args = parser.parse_args()
    print(json.dumps(report(args.base, args.head, args.subject), separators=(",", ":")))
