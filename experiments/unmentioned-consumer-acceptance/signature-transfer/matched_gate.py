"""Ordinary executable check for the very same derived cases, usable as an APatch verifier."""

import json
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    supplied, root = sys.argv[1:]
    cases = json.loads(Path(supplied).read_text())
    command = [
        sys.executable,
        "-IB",
        str(Path(__file__).with_name("call_forms.py")),
        "observe",
        root,
        "more_itertools",
        "windowed",
    ]
    values = json.loads(
        subprocess.check_output(
            command,
            text=True,
            timeout=40,
            input=json.dumps({"inputs": {k: v["input"] for k, v in cases.items()}}),
        )
    )["observed"]
    holds = (
        cases
        and cases.keys() == values.keys()
        and all(
            json.dumps(c["expected"], sort_keys=True)
            == json.dumps(values[k], sort_keys=True)
            for k, c in cases.items()
        )
    )
    sys.exit(0 if holds else 1)
