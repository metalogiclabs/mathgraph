#!/usr/bin/env python3
"""Public clean-source regression check. Run outside the L4YAML tree."""
import json
import re
import subprocess
import sys

GUARD = "Tests/Guards/Proofs/DispatchPrice.lean"
EXPECTED = {"stepHolders": 2128, "dispHolders": 435}


def observe(code, output):
    if code:
        return {"exit": code, "diagnostic": output[-1600:]}
    matches = re.findall(r"DispatchPrice prodTyped=[^\n]*?\bstepHolders=(\d+) dispHolders=(\d+)\b", output)
    if len(matches) != 1:
        return {"census_lines": len(matches)}
    return dict(zip(EXPECTED, map(int, matches[0])))


def main():
    if sys.argv[1:] != ["clean-guard"]:
        return 2
    try:
        run = subprocess.run(["lake", "env", "lean", GUARD], capture_output=True,
                             text=True, timeout=75)
    except (OSError, subprocess.TimeoutExpired):
        return 2
    if run.returncode not in (0, 1):
        return 2
    observed = observe(run.returncode, run.stdout + "\n" + run.stderr)
    print(json.dumps({"expected": EXPECTED, "observed": observed}))
    return int(EXPECTED != observed)


if __name__ == "__main__":
    sys.exit(main())
