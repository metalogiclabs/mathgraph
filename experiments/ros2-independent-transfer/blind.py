"""Check the preregistered ROS project MCAP fixtures against their SQLite counterparts."""

import argparse
import hashlib
import importlib.util
import json
import sqlite3
import subprocess
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
from rosbags.typesys import Stores, get_typestore

ROS = "2bc9e9d41f8aa4dada72a4a974ecc388f75056cd"
CHECK = "c818c48f13dc316c888d861240c9e8d6779d5777b466bf0ce6ee4cf74028ef5e"
BLOBS = {
    "a": (
        "b8fc30ee3a8a7c0398ea1289793c16fcc4196646",
        "baaa0158520a1881e320d63c8b2f2a3575063a65",
    ),
    "b": (
        "4e0d9e438fbab0f54f162b73139b5367f580491e",
        "2fedfc6a58abe1439034c4da1542b6bac3e60186",
    ),
}


def fetch(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for label, pins in BLOBS.items():
        name = f"rewriter_{label}"
        for kind, ext, pin in zip(
            ("mcap", "sqlite3"), ("mcap", "db3"), pins, strict=True
        ):
            file = directory / (name + "_0." + ext)
            if not file.exists():
                url = f"https://raw.githubusercontent.com/ros2/rosbag2/{ROS}/rosbag2_transport/test/resources/{kind}/{name}/{file.name}"
                with urllib.request.urlopen(url, timeout=75) as response:
                    data = response.read()
                assert (
                    hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
                    == pin
                )
                file.write_bytes(data)
            data = file.read_bytes()
            assert (
                hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == pin
            )


def check(directory, checker, scorer, out):
    assert hashlib.sha256(checker.read_bytes()).hexdigest() == CHECK
    spec = importlib.util.spec_from_file_location("qualified_scorer", scorer)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    store = get_typestore(Stores.ROS2_IRON)
    sources = {}
    for label in BLOBS:
        stem = "rewriter_" + label + "_0"
        with sqlite3.connect(
            f"file:{directory / (stem + '.db3')}?mode=ro&immutable=1", uri=True
        ) as db:
            sqlite = Counter(
                (t, n, ts, bytes(payload))
                for t, n, ts, payload in db.execute(
                    "SELECT t.name,t.type,m.timestamp,m.data FROM messages m JOIN topics t ON t.id=m.topic_id"
                )
            )
        with (directory / (stem + ".mcap")).open("rb") as fh:
            records = list(make_reader(fh).iter_messages())
        keys = Counter(
            (c.topic, s.name if s else None, m.log_time, m.data) for s, c, m in records
        )
        sources[label] = (sqlite, keys, records)
    inventory = {
        k: {
            "sqlite": sql.total(),
            "mcap": mc.total(),
            "byte_and_identity_matches": (sql & mc).total(),
            "types": sorted({r[1] or "" for r in mc}),
        }
        for k, (sql, mc, _) in sources.items()
    }
    rows = []
    for order in ("ab", "ba"):
        paths = [directory / f"rewriter_{k}_0.mcap" for k in order]
        for scope in ("shared", "file"):
            factory = DecoderFactory()
            counts = Counter()
            for k in order:
                sql, mc, records = sources[k]
                remaining = sql.copy()
                if scope == "file":
                    factory = DecoderFactory()
                counts["sqlite_only"] += (sql - mc).total()
                for s, c, m in records:
                    key = (c.topic, s.name if s else None, m.log_time, m.data)
                    if remaining[key] < 1:
                        counts["unmatched_mcap"] += 1
                        continue
                    remaining[key] -= 1
                    try:
                        expected = store.deserialize_cdr(key[3], key[1])
                    except Exception:  # noqa: BLE001 - registry coverage is measured per record.
                        counts["missing_reference"] += 1
                        continue
                    try:
                        native = factory.decoder_for(c.message_encoding, s)
                        actual = native(m.data)
                        equal = module.same(expected, actual, store)
                    except Exception:  # noqa: BLE001 - capture individual decoder refusals.
                        counts["undecodable"] += 1
                        continue
                    counts["matched_values" if equal else "wrong_values"] += 1
            independent = (
                "FAIL"
                if counts["wrong_values"]
                else "UNKNOWN"
                if any(
                    counts[k]
                    for k in (
                        "sqlite_only",
                        "unmatched_mcap",
                        "missing_reference",
                        "undecodable",
                    )
                )
                else "PASS"
            )
            for reference in ("embedded", "ros2_iron"):
                result = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        checker,
                        "--factory-scope",
                        scope,
                        "--reference-store",
                        reference,
                        *paths,
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                receipt = json.loads(result.stdout)
                assert (
                    result.returncode
                    == {"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[receipt["status"]]
                )
                for file in receipt["files"]:
                    file["file"] = Path(file["file"]).name
                rows.append(
                    {
                        "order": order,
                        "scope": scope,
                        "reference": reference,
                        "sqlite_comparison": dict(counts),
                        "sqlite_verdict": independent,
                        "receipt": receipt,
                    }
                )
    out.write_text(
        json.dumps({"source": ROS, "inventory": inventory, "rows": rows}, indent=2)
        + "\n"
    )
    print(inventory)
    for r in rows:
        print(
            r["order"],
            r["scope"],
            r["reference"],
            r["receipt"]["status"],
            r["sqlite_verdict"],
            r["sqlite_comparison"],
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("directory", "checker", "scorer", "out"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    fetch(a.directory)
    check(**vars(a))
