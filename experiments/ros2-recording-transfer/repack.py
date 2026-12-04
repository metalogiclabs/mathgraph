"""Build two controlled MCAP representations of the pinned public SQLite recording."""

import hashlib
import sqlite3
import sys
from pathlib import Path

from mcap.reader import make_reader
from mcap.writer import Writer
from rosbags.typesys import Stores, get_typestore

PIN = "2753e17c8ffeb50fd44d1768014f0fadc05fc184006c2c042abb7fdbef52e084"


def repack(source, target, mode):
    assert hashlib.sha256(source.read_bytes()).hexdigest() == PIN
    if mode not in ("embedded", "registry"):
        raise ValueError(mode)
    target.parent.mkdir(parents=True, exist_ok=True)
    store = get_typestore(Stores.ROS2_IRON)
    with sqlite3.connect(f"file:{source}?mode=ro&immutable=1", uri=True) as db:
        definitions = db.execute(
            "SELECT topic_type, encoding, encoded_message_definition FROM message_definitions ORDER BY id"
        ).fetchall()
        topics = db.execute(
            "SELECT id, name, type, serialization_format FROM topics ORDER BY id"
        ).fetchall()
        messages = db.execute(
            "SELECT topic_id, timestamp, data FROM messages ORDER BY timestamp, id"
        ).fetchall()
    with target.open("wb") as output:
        writer = Writer(output)
        writer.start(profile="ros2")
        schemas = {}
        serialized = {}
        for name, encoding, embedded in definitions:
            definition = (
                embedded
                if mode == "embedded"
                else store.generate_msgdef(name, ros_version=2)[0]
            )
            serialized[name] = definition.encode()
            schemas[name] = writer.register_schema(name, encoding, serialized[name])
        channels = {
            i: writer.register_channel(topic, fmt, schemas[name])
            for i, topic, name, fmt in topics
        }
        for i, timestamp, data in messages:
            writer.add_message(channels[i], timestamp, data, timestamp)
        writer.finish()
    with target.open("rb") as inp:
        reader = make_reader(inp)
        summary = reader.get_summary()
        assert {s.name: s.data for s in summary.schemas.values()} == serialized
        topic_details = {i: (topic, name, fmt) for i, topic, name, fmt in topics}
        assert {
            (c.topic, summary.schemas[c.schema_id].name, c.message_encoding)
            for c in summary.channels.values()
        } == set(topic_details.values())
        assert [
            (s.name, c.topic, m.log_time, m.data) for s, c, m in reader.iter_messages()
        ] == [
            (topic_details[i][1], topic_details[i][0], timestamp, data)
            for i, timestamp, data in messages
        ]
    return len(messages)


if __name__ == "__main__":
    source, destination = map(Path, sys.argv[1:])
    for mode in ("embedded", "registry"):
        target = destination / mode / "talker-iron" / "talker-iron.mcap"
        print(
            mode,
            repack(source, target, mode),
            hashlib.sha256(target.read_bytes()).hexdigest(),
        )
