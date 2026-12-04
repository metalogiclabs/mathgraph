"""Check per-message counts and counterexamples across architectures."""

import json
import sys
from pathlib import Path


def comparable(path, architecture):
    result = json.loads(path.read_text())
    rows = result["reports"] if "reports" in result else result["rows"]
    for row in rows:
        runtime = row["receipt"]["runtime"]
        assert runtime.pop("architecture") == architecture
        runtime.pop("python")
    return result, rows


def compare(left, right):
    summary = {}
    for prefix in ("blind", "diagnosed"):
        for decoder in ("released", "repaired"):
            key = prefix + "-" + decoder
            l, rows = comparable(left / (key + ".json"), "x86_64")
            r, _ = comparable(right / (key + ".json"), "aarch64")
            assert l == r and len(rows) == 8, key
            if "inventory" in l:
                assert [
                    (v["mcap"], v["sqlite"], v["byte_and_identity_matches"])
                    for v in l["inventory"].values()
                ] == [(150, 150, 150), (75, 75, 75)]
            summary[key] = [
                {
                    "order": x["order"],
                    "scope": x["scope"],
                    "reference": x["reference"],
                    "status": x["receipt"]["status"],
                    "matched": sum(f["matched"] for f in x["receipt"]["files"]),
                    "wrong": x["receipt"]["mismatches"],
                    "incomplete": x["receipt"]["unknown_observations_or_files"],
                }
                for x in rows
            ]
    return summary


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
