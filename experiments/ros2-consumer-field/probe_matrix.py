"""Exercise the portable checker with independently chosen recording sequences."""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from struct import pack

from check_recordings import inspect
from mcap.writer import Writer


def recording(
    path, typename, layout, values, change_id=False, encoding="ros2msg", empty=False
):
    pairs = list(zip(["measured", "reference"], values, strict=True))
    if layout:
        pairs.reverse()
    with path.open("wb") as stream:
        w = Writer(stream)
        w.start(profile="ros2")
        if change_id:
            w.register_schema("std_msgs/msg/Bool", "ros2msg", b"bool data\n")
        sid = w.register_schema(
            typename, encoding, "".join(f"float64 {k}\n" for k, _ in pairs).encode()
        )
        cid = w.register_channel("/bench", "cdr", sid)
        if not empty:
            w.add_message(
                cid,
                100,
                b"\x00\x01\x00\x00" + pack("<dd", *(value for _, value in pairs)),
                100,
            )
        w.finish()


def main(stage, fixture, out):
    records = []
    with tempfile.TemporaryDirectory() as temp:
        a, b = Path(temp) / "a.mcap", Path(temp) / "b.mcap"
        for values in [(48.0, 17.0), (-3.0, 19.0), (1.25, -2.5), (0.0, 91.0)]:
            recording(a, "bench_msgs/msg/A", False, values)
            for different_id in (False, True):
                for rename in (False, True):
                    for reorder in (False, True):
                        recording(
                            b,
                            "bench_msgs/msg/B" if rename else "bench_msgs/msg/A",
                            reorder,
                            values,
                            different_id,
                        )
                        want = (
                            "FAIL"
                            if stage == "released"
                            and not different_id
                            and (rename or reorder)
                            else "PASS"
                        )
                        shared = inspect([a, b, a])
                        fresh = inspect([a, b, a], "file")
                        assert shared["status"] == want and fresh["status"] == "PASS", (
                            values,
                            different_id,
                            rename,
                            reorder,
                            shared,
                        )
                        assert (
                            shared["unknown_observations_or_files"] == 0
                            and fresh["unknown_observations_or_files"] == 0
                        )
                        records.append(
                            {
                                "values": values,
                                "changed_id": different_id,
                                "changed_name": rename,
                                "changed_order": reorder,
                                "expected": want,
                                "observed": shared["status"],
                                "fresh": fresh["status"],
                                "examples": shared["first_mismatches"],
                            }
                        )
        recording(b, "bench_msgs/msg/A", False, (1, 2), encoding="unsupported")
        controls = {"unsupported": inspect([a, b])}
        recording(b, "bench_msgs/msg/A", False, (1, 2), empty=True)
        controls["empty"] = inspect([a, b])
        controls["missing"] = inspect([a, Path(temp) / "absent.mcap"])
        assert all(v["status"] == "UNKNOWN" for v in controls.values())
        public = inspect(
            [
                fixture / "chatter/chatter.mcap",
                fixture / "eloquent-twist/eloquent-twist.mcap",
            ]
        )
        assert (
            public["mismatches"] == (4 if stage == "released" else 0)
            and public["unknown_observations_or_files"] == 0
        )
        assert sum(f["messages"] for f in public["files"]) == 11
    cli = {}
    script = Path(__file__).with_name("check_recordings.py")
    pair = [
        fixture / "chatter/chatter.mcap",
        fixture / "eloquent-twist/eloquent-twist.mcap",
    ]
    for label, options, paths, want in [
        ("shared", [], pair, 1 if stage == "released" else 0),
        ("fresh", ["--factory-scope", "file"], pair, 0),
        ("missing", [], [pair[0], fixture / "absent.mcap"], 2),
    ]:
        proc = subprocess.run(
            [sys.executable, script, *options, *paths],
            text=True,
            capture_output=True,
            timeout=45,
            check=False,
        )
        result = json.loads(proc.stdout)
        assert (
            proc.returncode == want
            and result["status"] == {0: "PASS", 1: "FAIL", 2: "UNKNOWN"}[want]
        )
        assert result["measured_runtime_stable"]
        cli[label] = {"exit": proc.returncode, "status": result["status"]}
    res = {
        "cli": cli,
        "stage": stage,
        "counts": dict(Counter(x["observed"] for x in records)),
        "matrix": records,
        "controls": {k: v["status"] for k, v in controls.items()},
        "public_recordings": public,
    }
    out.write_text(json.dumps(res, indent=2) + "\n")
    print(stage, res["counts"], public["status"], res["controls"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["released", "repaired"])
    p.add_argument("fixtures", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    main(a.stage, a.fixtures, a.out)
