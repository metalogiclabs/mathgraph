"""Reproduce the preregistered transfer, preserve failures, then run diagnostic controls."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from repack import PIN, repack

HERE = Path(__file__).resolve().parent
UPSTREAM = "ce83d8e3b9eee8aaf19ea4445536afaebf7ff02e"


def qualify(known, patched, frozen, current, result, input_bag=None):
    result.mkdir(parents=True, exist_ok=False)
    bag = result / "talker-iron.db3"
    if input_bag:
        data = input_bag.read_bytes()
    else:
        url = f"https://media.githubusercontent.com/media/foxglove/mcap/{UPSTREAM}/testdata/db3/talker-iron.db3"
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read()
    assert hashlib.sha256(data).hexdigest() == PIN
    bag.write_bytes(data)
    primary = result / "primary"
    primary.mkdir()
    converter = Path(sys.executable).parent / "rosbags-convert"
    converted = subprocess.run(
        [
            converter,
            "--src",
            bag,
            "--dst",
            primary / "talker-iron",
            "--dst-storage",
            "mcap",
            "--src-typestore",
            "ros2_iron",
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    image = primary / "talker-iron" / "talker-iron.mcap"
    conversion = {
        "exit": converted.returncode,
        "stdout": converted.stdout,
        "stderr": converted.stderr,
        "bytes": image.stat().st_size if image.exists() else 0,
    }
    for mode in ("embedded", "registry"):
        repack(bag, result / mode / "talker-iron" / "talker-iron.mcap", mode)
    plan = [
        (repr_, revision, reference, decoder)
        for repr_ in ("primary", "embedded", "registry")
        for revision, reference in [
            ("frozen", "embedded"),
            ("current", "embedded"),
            ("current", "ros2_iron"),
        ]
        if repr_ != "primary" or revision == "frozen"
        for decoder in ("released", "repaired")
    ]

    def evaluate(cell):
        representation, revision, reference, decoder = cell
        env = os.environ.copy()
        if decoder == "repaired":
            env["PYTHONPATH"] = os.pathsep.join(
                str(patched / "python" / p) for p in ("mcap", "mcap-ros2-support")
            )
        else:
            env.pop("PYTHONPATH", None)
        label = "_".join(cell)
        output = result / (label + ".json")
        args = [
            sys.executable,
            "-B",
            HERE / "score.py",
            known,
            result / representation,
            result,
            frozen if revision == "frozen" else current,
            output,
        ]
        if reference != "embedded":
            args.extend(["--reference-store", reference])
        subprocess.run(args, env=env, check=True, stdout=subprocess.DEVNULL)
        rows = json.loads(output.read_text())
        assert len(rows) == 8
        return label, {
            "decisions": dict(Counter(r["checker"] for r in rows)),
            "external_reference": dict(Counter(r["independent"] for r in rows)),
            "false_pass": sum(
                r["checker"] == "PASS" and r["independent"] != "PASS" for r in rows
            ),
            "false_fail": sum(
                r["checker"] == "FAIL" and r["independent"] == "PASS" for r in rows
            ),
            "verdict_disagreements": sum(
                r["checker"] != r["independent"] for r in rows
            ),
        }

    with ThreadPoolExecutor(max_workers=3) as jobs:
        scores = dict(jobs.map(evaluate, plan))
    summary = {
        "source_sha256": PIN,
        "converter": conversion,
        "frozen_sha256": hashlib.sha256(frozen.read_bytes()).hexdigest(),
        "current_sha256": hashlib.sha256(current.read_bytes()).hexdigest(),
        "scores": scores,
    }
    (result / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    for label, score in scores.items():
        if "_current_ros2_iron_" in label:
            assert score["verdict_disagreements"] == 0, label
    assert scores["registry_current_embedded_repaired"]["decisions"] == {"PASS": 8}
    assert scores["embedded_current_ros2_iron_repaired"]["decisions"] == {"FAIL": 8}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("known", "patched", "frozen", "current", "result"):
        p.add_argument(name, type=Path)
    p.add_argument("--input-bag", type=Path)
    qualify(**vars(p.parse_args()))
