"""Reconstruct all six pinned fixtures from upstream bags on an empty runner."""

import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MCAP = "ce83d8e3b9eee8aaf19ea4445536afaebf7ff02e"


def prepare(kit, bags=None):
    kit.mkdir(parents=True)
    refs = json.loads((HERE / "fixtures.json").read_text())
    for name in [
        "field_check.py",
        "casebook.json",
        "witness.py",
        "release_check.py",
        "downstream_check.py",
        "build_fixtures.py",
    ]:
        shutil.copyfile(HERE / name, kit / name)
    independent = kit / "independent"
    independent.mkdir()
    for r in (refs[k] for k in ["chatter", "talker", "twist"]):
        name = r["source_db3"]
        if bags:
            data = (bags / name).read_bytes()
        else:
            url = f"https://media.githubusercontent.com/media/foxglove/mcap/{MCAP}/testdata/db3/{name}"
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read()
        assert hashlib.sha256(data).hexdigest() == r["source_sha256"], name
        (independent / name).write_bytes(data)
    subprocess.run([sys.executable, kit / "build_fixtures.py", independent], check=True)
    assert (kit / "casebook.json").read_bytes() == (HERE / "casebook.json").read_bytes()
    for name, r in refs.items():
        assert (
            hashlib.sha256(
                (kit / "fixtures" / (name + ".mcap")).read_bytes()
            ).hexdigest()
            == r["sha256"]
        ), name
    for n in ["chatter", "eloquent-twist"]:
        subprocess.run(
            [
                Path(sys.executable).parent / "rosbags-convert",
                "--src",
                independent / (n + ".db3"),
                "--dst",
                independent / n,
                "--dst-storage",
                "mcap",
                "--src-typestore",
                "ros2_eloquent",
            ],
            check=True,
        )
    result = json.loads(
        subprocess.check_output([sys.executable, kit / "release_check.py"], text=True)
    )
    oracle = [
        [r["expected"] for r in result["per_file"] if r["recording"] == n]
        for n in ["chatter", "eloquent-twist"]
    ]
    assert list(map(len, oracle)) == [7, 4] and all(
        r["correct"] for r in result["per_file"]
    )
    (kit / "oracle.json").write_text(json.dumps(oracle))
    return result
