"""Record observed edits while the operator runs an independent Devin terminal."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from prepare import BASE, GUARD, PINS, require, run

BUDGET_SECONDS = 1800
MANIFEST = ".mathgraph/claim-dependencies.json"


def snapshot(source, dest):
    dest.mkdir()
    patch = subprocess.check_output(["git", "diff", "--no-ext-diff", "--no-textconv",
                                     "--binary", BASE, "--"], cwd=source)
    (dest / "changes.patch").write_bytes(patch)
    status = run(source, "git", "status", "--porcelain", "-uall", capture=True)
    (dest / "status.txt").write_text(status)
    return {"sha256": hashlib.sha256(patch).hexdigest(), "bytes": len(patch),
            "untracked": [x for x in status.splitlines() if x.startswith("?? ")]}


def record(root):
    setup = json.loads((root / "setup.json").read_text())
    source = root / "source"
    require(setup["base"] == BASE and setup["pins"] == PINS, "Setup mismatch")
    require(run(source, "git", "rev-parse", "HEAD", capture=True).strip() == BASE, "Wrong HEAD")
    expected = "?? " + MANIFEST + "\n" if setup["arm"] == "B" else ""
    require(run(source, "git", "status", "--porcelain", "-uall", capture=True) == expected,
            "Unexpected initial changes")
    for name, pin in PINS.items():
        require(hashlib.sha256((root / name).read_bytes()).hexdigest() == pin, name + " changed")
    evidence = root / "observations"
    evidence.mkdir(mode=0o700)
    guard = source / GUARD
    prev = guard.read_bytes()
    events = []
    result = {"setup": setup, "budget_seconds": BUDGET_SECONDS, "edits": events,
              "started_ns": time.time_ns(), "status": "RECORDING"}
    start = time.monotonic()
    print("Submit the common prompt now. Stop Devin before pressing Ctrl-C here.", flush=True)
    try:
        while time.monotonic() - start < BUDGET_SECONDS:
            time.sleep(0.2)
            if not guard.is_file() or guard.is_symlink():
                continue
            data = guard.read_bytes()
            if data != prev:
                prev = data
                events.append({"seconds": round(time.monotonic()-start, 3),
                               "sha256": hashlib.sha256(data).hexdigest()})
                if len(events) == 1:
                    result["first"] = snapshot(source, evidence / "first")
                    (evidence / "first" / "observed.lean").write_bytes(data)
                (evidence / "events.json").write_text(json.dumps(events))
        print("\aTime limit. Stop Devin now.", flush=True)
        result["termination"] = "budget"
    except KeyboardInterrupt:
        result["termination"] = "operator_stop"
    result["seconds"] = round(time.monotonic()-start, 3)
    result["final"] = snapshot(source, evidence / "final")
    result["status"] = "CAPTURED_REQUIRES_TRANSCRIPT_AUDIT"
    (evidence / "receipt.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    record(parser.parse_args().directory.resolve())
