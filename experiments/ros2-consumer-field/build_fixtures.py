"""Build MCAP containers without changing the ROS 2 payload bytes; derive independent expectations."""
import hashlib
import json
import sqlite3
import struct
import sys
from pathlib import Path

from mcap.writer import Writer
from rosbags.typesys import Stores, get_typestore, get_types_from_msg

base = Path(__file__).resolve().parent
out = base / "fixtures"
out.mkdir(exist_ok=True)
bags = Path(sys.argv[1])
types = get_typestore(Stores.ROS2_HUMBLE)
expected = {}
sources = {}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def render(msg, typename):
    if typename == "std_msgs/msg/String":
        return {"type": typename, "data": msg.data}
    if typename == "geometry_msgs/msg/Twist":
        return {"type": typename, "linear": [msg.linear.x, msg.linear.y, msg.linear.z],
                "angular": [msg.angular.x, msg.angular.y, msg.angular.z]}
    return {"type": typename, "bearing_c": msg.bearing_c, "ambient_c": msg.ambient_c}


def write(name, topic, typename, definition, rows, dummy=False, endian_note=None):
    path = out / (name + ".mcap")
    reference = get_typestore(Stores.ROS2_HUMBLE)
    if typename.startswith("bench_msgs"):
        reference.register(get_types_from_msg(definition, typename))
    expected[name] = []
    with path.open("wb") as stream:
        writer = Writer(stream)
        writer.start(profile="ros2", library="MathGraph offline evidence fixture")
        if dummy:
            writer.register_schema("std_msgs/msg/Bool", "ros2msg", b"bool data\n")
        sid = writer.register_schema(typename, "ros2msg", definition.encode())
        cid = writer.register_channel(topic, "cdr", sid)
        for seq, (t, raw) in enumerate(rows):
            writer.add_message(cid, t, raw, t, seq)
            expected[name].append(render(reference.deserialize_cdr(raw, typename), typename))
        writer.finish()
    return {"schema_id": sid, "type": typename, "definition": definition, "topic": topic,
            "payloads": [digest(raw) for _, raw in rows], "sha256": digest(path.read_bytes())}


for name, filename, topic in [
    ("chatter", "chatter.db3", "/chatter"),
    ("talker", "talker-humble.db3", "/topic"),
    ("twist", "eloquent-twist.db3", "/turtle1/cmd_vel"),
]:
    path = bags / filename
    with sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True) as conn:
        tid, typename = conn.execute("select id,type from topics where name=?", (topic,)).fetchone()
        rows = conn.execute("select timestamp,data from messages where topic_id=? order by id", (tid,)).fetchall()
    definition = types.generate_msgdef(typename, ros_version=2)[0]
    for suffix, dummy in ([("", False), ("-id2", True)] if name == "twist" else [("", False)]):
        key = name + suffix
        sources[key] = write(key, topic, typename, definition, rows, dummy)
        sources[key].update({"source_db3": filename, "source_sha256": digest(path.read_bytes())})

for name, swapped, delta in [("bench-a", False, 0), ("bench-b", True, 1)]:
    labels = ["bearing_c", "ambient_c"]
    if swapped:
        labels.reverse()
    fields = "".join(f"float64 {field}\n" for field in labels)
    rows = []
    for i in range(3):
        values = {"bearing_c": 81.0 + i + delta, "ambient_c": 22.0 + i + delta}
        rows.append((1000000000 + i, b"\x00\x01\x00\x00" + struct.pack("<dd", *(values[x] for x in labels))))
    sources[name] = write(name, "/bench/temperature", "bench_msgs/msg/Temperatures", fields, rows)

cases = {}
for key, first, second, fresh in [
    ("single-recording",None,"twist",False), ("same-definition","chatter","talker",False),
    ("distinct-schema-ids","chatter","twist-id2",False),
    ("real-recordings-reused-id","chatter","twist",False),
    ("real-recordings-fresh-factory","chatter","twist",True),
    ("unchanged-temperature-definition","bench-a","bench-a",False),
    ("same-type-revised-definition","bench-a","bench-b",False),
    ("same-type-reverse-order","bench-b","bench-a",False),
    ("temperature-fresh-factory","bench-a","bench-b",True),
]:
    cases[key] = {"input": {"first": first, "second": second, "fresh": fresh},
                  "expected": expected[second]}
(base/"casebook.json").write_text(json.dumps({"version":1,"claims":{"file-schema":cases}},indent=2)+"\n")
(base/"fixtures.json").write_text(json.dumps(sources,indent=2)+"\n")
