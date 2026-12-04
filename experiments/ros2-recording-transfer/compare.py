"""Require agreement on the transfer evidence and observed values across runners."""

import argparse
import json
from pathlib import Path


def compare(left, right):
    def read(folder):
        return {p.stem: json.loads(p.read_text()) for p in folder.glob("*.json")}

    a, b = read(left), read(right)
    assert a.keys() == b.keys() and len(a) == 15
    sa, sb = a.pop("summary"), b.pop("summary")
    assert sa == sb
    count = 0
    for label, rows in a.items():
        assert len(rows) == 8 and len(b[label]) == 8
        for row, other in zip(rows, b[label], strict=True):
            assert row == other, (label, row["order"], row["scope"])
            count += 1
    return {"paired_conditions": count, "recordings_held_out": 1, **sa}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for x in ("left", "right"):
        p.add_argument(x, type=Path)
    print(json.dumps(compare(**vars(p.parse_args())), indent=2))
