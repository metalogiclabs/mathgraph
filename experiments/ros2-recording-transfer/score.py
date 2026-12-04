"""Score the remaining pinned public bag against its original SQLite data."""

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
from dataclasses import is_dataclass
from pathlib import Path

import numpy as np
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
from rosbags.typesys import Stores, get_typestore

HASHES = {
    "chatter": "329aff9fa9f297ea3f864ec02bfe3f1c0f95ff8665089e8c14d0901718e9fb75",
    "eloquent-twist": "8a7773ce9a299a115c01ad0f8125823d9b45603d75c9bcdfc1c1a611b3fc8bdb",
    "talker-iron": "2753e17c8ffeb50fd44d1768014f0fadc05fc184006c2c042abb7fdbef52e084",
}
ORDERS = [
    (a, b)
    for known in ("chatter", "eloquent-twist")
    for a, b in ((known, "talker-iron"), ("talker-iron", known))
]


def same(expected, actual, store):
    if is_dataclass(expected):
        actual_type = getattr(actual, "_type", None)
        if actual_type != expected.__msgtype__.replace("/msg/", "/"):
            return False
        return all(
            hasattr(actual, name)
            and same(getattr(expected, name), getattr(actual, name), store)
            for name, _ in store.fielddefs[expected.__msgtype__][1]
        )
    if isinstance(expected, (bytes, list, tuple, np.ndarray)):
        return len(expected) == len(actual) and all(
            same(x, y, store) for x, y in zip(expected, actual, strict=True)
        )
    return bool(expected == actual)


def original(path, name):
    db = path / (name + ".db3")
    assert hashlib.sha256(db.read_bytes()).hexdigest() == HASHES[name]
    with sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True) as connection:
        return connection.execute(
            "select t.name,t.type,m.timestamp,m.data from messages m join topics t on t.id=m.topic_id order by m.timestamp,m.id"
        ).fetchall()


def run(known, new, source, checker, reference_store=None):
    receipts = []
    for order in ORDERS:
        for scope in ("shared", "file"):
            factory = DecoderFactory()
            flags = []
            paths = []
            notes = []
            for name in order:
                directory = new if name == "talker-iron" else known
                mcap = directory / name / (name + ".mcap")
                paths.append(mcap)
                try:
                    raw_rows = original(
                        source if name == "talker-iron" else known, name
                    )
                    store = get_typestore(
                        Stores.ROS2_IRON
                        if name == "talker-iron"
                        else Stores.ROS2_ELOQUENT
                    )
                    if scope == "file":
                        factory = DecoderFactory()
                    with mcap.open("rb") as data:
                        rows = list(make_reader(data).iter_messages())
                    if not rows or len(rows) != len(raw_rows):
                        raise ValueError(
                            "container and original message counts disagree"
                        )
                    verdicts = []
                    for (schema, ch, msg), (topic, typename, timestamp, payload) in zip(
                        rows, raw_rows, strict=True
                    ):
                        if (ch.topic, schema.name, msg.log_time, msg.data) != (
                            topic,
                            typename,
                            timestamp,
                            payload,
                        ):
                            raise ValueError("source identity differs")
                        ref = store.deserialize_cdr(payload, typename)
                        try:
                            native = factory.decoder_for(ch.message_encoding, schema)
                            if native is None:
                                raise ValueError("no native decoder")
                            decoded = native(msg.data)
                            verdicts.append(same(ref, decoded, store))
                        except Exception as exc:  # noqa: BLE001 - preserve errors from independent decoder and container backends as incomplete evidence.
                            notes.append(
                                f"{name}/{topic}@{timestamp}: {type(exc).__name__}: {exc}"
                            )
                    flags.append(verdicts)
                except Exception as exc:  # noqa: BLE001 - preserve errors from independent decoder and container backends as incomplete evidence.
                    notes.append(f"{name}: {type(exc).__name__}: {exc}")
            proc = subprocess.run(
                [
                    sys.executable,
                    checker,
                    "--factory-scope",
                    scope,
                    *(
                        ["--reference-store", reference_store]
                        if reference_store
                        else []
                    ),
                    *paths,
                ],
                text=True,
                capture_output=True,
                check=False,
                timeout=75,
            )
            receipt = json.loads(proc.stdout)
            wrong = sum(not flag for row in flags for flag in row)
            ref_status = "FAIL" if wrong else "UNKNOWN" if notes else "PASS"
            receipts.append(
                {
                    "order": list(order),
                    "scope": scope,
                    "matched_by_file": [sum(x) for x in flags],
                    "messages_by_file": [len(x) for x in flags],
                    "mismatches": wrong,
                    "independent": ref_status,
                    "checker": receipt["status"],
                    "checker_exit": proc.returncode,
                    "checker_mismatches": receipt["mismatches"],
                    "checker_incomplete": receipt["unknown_observations_or_files"],
                    "checker_diagnostics": [f["diagnostics"] for f in receipt["files"]],
                    "reference_store": receipt.get("reference_store", "embedded"),
                    "registry_definitions_sha256": receipt.get(
                        "registry_definitions_sha256", {}
                    ),
                    "examples": receipt["first_mismatches"],
                    "unknowns": notes,
                    "record_digests": [
                        f["consumed_records_sha256"] for f in receipt["files"]
                    ],
                    "checker_digest": receipt["runtime"]["checker_sha256"],
                    "decoder_digest": receipt["runtime"]["selected_module_sha256"][
                        "mcap_ros2.decoder"
                    ],
                }
            )
    return receipts


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for n in ("known", "new", "source", "checker", "out"):
        p.add_argument(n, type=Path)
    p.add_argument("--reference-store")
    a = p.parse_args()
    rows = run(a.known, a.new, a.source, a.checker, a.reference_store)
    a.out.write_text(json.dumps(rows, indent=2) + "\n")
    for r in rows:
        print(
            "/".join(r["order"]),
            r["scope"],
            r["independent"],
            r["mismatches"],
            r["messages_by_file"],
            r["unknowns"],
        )
    assert all(
        r["checker_exit"] == {"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[r["checker"]]
        for r in rows
    )
