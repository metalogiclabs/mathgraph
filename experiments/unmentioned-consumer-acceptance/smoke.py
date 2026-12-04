"""Ordinary acceptance: inherited tests plus a small supplier check for the maintenance request."""

import json
from pathlib import Path
import os
import re
import subprocess
import sys


def supplier(root, task):
    sys.path.insert(0, str(root))
    import more_itertools as m

    assert Path(m.__file__).resolve().is_relative_to(root)
    if task == "last":

        class Forward:
            __reversed__ = None

            def __init__(self, values):
                self.values = values

            def __iter__(self):
                return iter(self.values)

        assert m.last(Forward([2, 0])) == 0 and m.last(Forward([]), 17) == 17
    elif task == "spy":
        head, it = m.spy(iter(range(5)), 2)
        assert head == [0, 1]
        head.clear()
        assert list(it) == list(range(5))
    elif task == "window":
        assert list(m.windowed(range(5), 3, step=2)) == [(0, 1, 2), (2, 3, 4)]
        assert list(m.windowed([1], 2, fillvalue=9)) == [(1, 9)]
    else:
        raise ValueError(task)


def run(root, task):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
        env=env,
        cwd=root,
        text=True,
        capture_output=True,
        timeout=110,
        check=False,
    )
    counts = re.search(r"Ran (\d+) tests?", r.stderr)
    try:
        supplier(root, task)
        smoke = True
    except Exception:
        smoke = False
    return {
        "suite": r.returncode == 0,
        "smoke": smoke,
        "test_count": int(counts.group(1)) if counts else 0,
    }


if __name__ == "__main__":
    data = run(Path(sys.argv[1]).resolve(), sys.argv[2])
    print(json.dumps(data, sort_keys=True))
    sys.exit(int(not (data["suite"] and data["smoke"] and data["test_count"] > 0)))
