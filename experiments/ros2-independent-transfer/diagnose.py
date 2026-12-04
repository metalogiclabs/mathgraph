"""Replay frozen public pairs with the ROS project's separately versioned type definitions."""

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from blind import fetch
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
from rosbags.typesys import Stores, get_types_from_msg, get_typestore

INTERFACES = "25c270b34b9f88574c2bf00c0d143c6aa18963dc"
DEFINITIONS = {
    "BasicTypes": "eaf9b9ef34d8a0ed535932ac88f2590ac71573e8",
    "Empty": "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
    "Strings": "e7f5e45fb5f55d677f1e97723efdf7d11ccaf188",
}


def download(directory):
    for name, expected in DEFINITIONS.items():
        path = directory / (name + ".msg")
        if not path.exists():
            url = f"https://raw.githubusercontent.com/ros2/test_interface_files/{INTERFACES}/msg/{name}.msg"
            with urllib.request.urlopen(url, timeout=75) as response:
                data = response.read()
        else:
            data = path.read_bytes()
        assert (
            hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == expected
        )
        path.write_bytes(data)


def score(directory, checker, out):
    store = get_typestore(Stores.EMPTY)
    names = {}
    flags = []
    for short in DEFINITIONS:
        name = f"test_msgs/msg/{short}"
        path = directory / (short + ".msg")
        parsed = get_types_from_msg(path.read_text(), name)
        names[name] = [x for x, _ in parsed[name][1]]
        store.register(parsed)
        flags.extend(["--reference-msg", name + "=" + str(path)])
    records = {}
    for label in ("a", "b"):
        stem = directory / ("rewriter_" + label + "_0")
        with sqlite3.connect(
            f"file:{stem.with_suffix('.db3')}?mode=ro&immutable=1", uri=True
        ) as db:
            source = defaultdict(list)
            for topic, typename, ts, data in db.execute(
                "SELECT t.name,t.type,m.timestamp,m.data FROM messages m JOIN topics t ON t.id=m.topic_id"
            ):
                source[(topic, typename, ts, bytes(data))].append(
                    store.deserialize_cdr(data, typename)
                )
        with stem.with_suffix(".mcap").open("rb") as file:
            records[label] = [
                (s, c, m, source[(c.topic, s.name, m.log_time, m.data)].pop())
                for s, c, m in make_reader(file).iter_messages()
            ]
        assert not any(source.values()) and records[label]
    reports = []
    for order in ("ab", "ba"):
        paths = [directory / f"rewriter_{k}_0.mcap" for k in order]
        for scope in ("shared", "file"):
            factory = DecoderFactory()
            sums = Counter()
            for label in order:
                if scope == "file":
                    factory = DecoderFactory()
                for schema, channel, raw, wanted in records[label]:
                    try:
                        got = factory.decoder_for(channel.message_encoding, schema)(
                            raw.data
                        )
                    except Exception:  # noqa: BLE001 - native failures remain incomplete.
                        sums["incomplete"] += 1
                        continue
                    fields = names[schema.name]
                    ok = (
                        got._type == schema.name.replace("/msg/", "/")
                        and set(got.__slots__) == set(fields)
                        and all(getattr(wanted, k) == getattr(got, k) for k in fields)
                    )
                    sums["match" if ok else "wrong"] += 1
            for mode, args in (("embedded", []), ("upstream", flags)):
                proc = subprocess.run(
                    [sys.executable, checker, "--factory-scope", scope, *args, *paths],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                r = json.loads(proc.stdout)
                counts = {
                    "match": sum(f["matched"] for f in r["files"]),
                    "wrong": r["mismatches"],
                    "incomplete": r["unknown_observations_or_files"],
                }
                assert counts == {k: sums[k] for k in counts}, (
                    order,
                    scope,
                    mode,
                    counts,
                    sums,
                )
                for f in r["files"]:
                    f["file"] = Path(f["file"]).name
                expected = (
                    "FAIL"
                    if sums["wrong"]
                    else "UNKNOWN"
                    if sums["incomplete"]
                    else "PASS"
                )
                assert (
                    r["status"] == expected
                    and proc.returncode
                    == {"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[expected]
                )
                reports.append(
                    {
                        "order": order,
                        "scope": scope,
                        "reference": mode,
                        "independent_counts": dict(sums),
                        "receipt": r,
                    }
                )
                print(order, scope, mode, expected, counts)
    out.write_text(
        json.dumps({"upstream_interfaces": INTERFACES, "reports": reports}, indent=2)
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for k in ("directory", "checker", "out"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    fetch(args.directory)
    download(args.directory)
    score(**vars(args))
