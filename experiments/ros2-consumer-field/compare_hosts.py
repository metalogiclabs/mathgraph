"""Verify raw case decisions, gate exits and cross-host agreement before combining counts."""

import hashlib
import json
import statistics
import sys
from pathlib import Path


def read(root, name):
    return json.loads((root / name).read_text())


def reduced(root):
    rows = read(root, "events.json")
    stats = read(root, "summary.json")
    assert len(rows) == 11 and len({r["phase"] for r in rows}) == 11
    outcomes = []
    for row in rows:
        assert {(g["arm"], g["policy"]) for g in row["gates"]} == {
            (arm, policy)
            for arm in ("ordinary", "apatch", "mathgraph")
            for policy in ("fresh", "cached")
        }
        for gate in row["gates"]:
            assert gate["verdicts"] == row["expected"]
            verdicts = list(gate["verdicts"].values())
            if "exit" in gate:
                assert (gate["exit"] == 0) == all(v == "PASS" for v in verdicts)
        outcomes.append([row["phase"], row["expected"], row["oracle"]])
    by_phase = {r["phase"]: r for r in rows}
    split = by_phase["consumer-axis-swap"]
    assert all(split["oracle"]["supplier_case_passes"].values())
    assert split["oracle"]["downstream_message_passes"]["reuse_after_reset"][1] == [
        False,
        False,
        True,
        True,
    ]
    assert (
        by_phase["released-dependency"]["oracle"]["downstream_message_passes"][
            "fresh_context"
        ][1]
        == [True] * 4
    )
    assert (
        by_phase["released-dependency"]["oracle"]["downstream_message_passes"][
            "reuse_after_reset"
        ][1]
        == [False] * 4
    )
    assert all(
        r["wrong_pass"] == 0 and r["claim_verdicts"] == 22
        for modes in stats.values()
        for r in modes.values()
    )
    timing = {
        arm: {
            policy: round(
                statistics.median(
                    g["seconds"]
                    for row in rows
                    for g in row["gates"]
                    if g["arm"] == arm and g["policy"] == policy
                ),
                4,
            )
            for policy in ("fresh", "cached")
        }
        for arm in stats
    }
    portable = {}
    for stage in ["released", "repaired"]:
        probe = read(root, "portable-" + stage + ".json")
        assert len(probe["matrix"]) == 32
        assert probe["counts"] == (
            {"PASS": 20, "FAIL": 12} if stage == "released" else {"PASS": 32}
        )
        assert set(probe["controls"].values()) == {"UNKNOWN"}
        assert all(r["fresh"] == "PASS" for r in probe["matrix"])
        public = probe["public_recordings"]
        assert (
            public["measured_runtime_stable"]
            and public["unknown_observations_or_files"] == 0
        )
        if stage == "released":
            assert (
                public["first_mismatches"][0]["expected"] == "geometry_msgs/msg/Twist"
            )
        # Exclude runner paths, timings and machine identity from behavioral comparison.
        portable[stage] = {
            "counts": probe["counts"],
            "cli": probe["cli"],
            "controls": probe["controls"],
            "matrix": probe["matrix"],
            "public_mismatches": public["first_mismatches"],
            "public_record_digests": [
                f["consumed_records_sha256"] for f in public["files"]
            ],
            "selected_modules": public["runtime"]["selected_module_sha256"],
        }
    assert (
        portable["released"]["selected_modules"]["mcap_ros2.decoder"]
        != portable["repaired"]["selected_modules"]["mcap_ros2.decoder"]
    )
    return [outcomes, portable], {
        "portable": {k: v["counts"] for k, v in portable.items()},
        "gate_median_seconds": timing,
        "gate_counts": stats,
        "setup": read(root, "setup.json"),
        "runtime": read(root, "runtime.json"),
    }


def main(folders):
    reports = {}
    reference = None
    for folder in folders:
        outcomes, entry = reduced(folder)
        if reference is None:
            reference = outcomes
        else:
            assert reference == outcomes, "between-host behavioral disagreement"
        host = entry["runtime"]["architecture"]
        assert host not in reports
        reports[host] = entry
    assert set(reports) == {"x86_64", "aarch64"}, sorted(reports)
    payload = json.dumps(reference, sort_keys=True, separators=(",", ":")).encode()
    merged = {
        "hosts": reports,
        "behavioral_sha256": hashlib.sha256(payload).hexdigest(),
        "claim_verdicts": sum(
            v["claim_verdicts"]
            for h in reports.values()
            for a in h["gate_counts"].values()
            for v in a.values()
        ),
        "unique_edits_or_states": len(reference[0]),
        "new_downstream_revision": False,
    }
    print(json.dumps(merged, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(list(map(Path, sys.argv[1:])))
