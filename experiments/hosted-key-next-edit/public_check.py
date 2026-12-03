"""Ordinary native tests. APatch invokes this exact command for its live requirement."""

import json
from pathlib import Path
import subprocess
import sys


def main():
    book = json.loads(Path(".mathgraph/cases.json").read_text())["claims"][
        "key-identity"
    ]
    inputs = {k: v["input"] for k, v in book.items()}
    completed = subprocess.run(
        [str(Path("witness").resolve()), "key-identity", "--observe-cases"],
        input=json.dumps({"inputs": inputs}),
        text=True,
        capture_output=True,
        check=True,
    )
    values = json.loads(completed.stdout)["observed"]
    if values.keys() != book.keys():
        raise ValueError("partial result")
    fail = [
        {"id": k, **v, "observed": values[k]}
        for k, v in book.items()
        if values[k] != v["expected"]
    ]
    print(
        json.dumps(
            {
                "total": len(book),
                "mismatches": len(fail),
                "first": fail[0] if fail else None,
            },
            ensure_ascii=True,
        )
    )
    return int(bool(fail))


if __name__ == "__main__":
    sys.exit(main())
