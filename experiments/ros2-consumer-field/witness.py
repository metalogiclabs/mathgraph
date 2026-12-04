#!/usr/bin/env python3
"""Observe the public read_ros2_messages API over separate files in one process."""
import json
import sys
from pathlib import Path

root = Path.cwd()
sys.path[:0] = [str(root / "python/mcap"), str(root / "python/mcap-ros2-support")]
from mcap.reader import make_reader
from mcap_ros2 import decoder
from mcap_ros2.reader import read_ros2_messages

bundle = root / ".mathgraph"
Factory = getattr(decoder, "DecoderFactory", None)


def fields(msg):
    typename = msg._type
    package, name = typename.split("/")
    result = {"type": f"{package}/msg/{name}"}
    if name == "String":
        result["data"] = msg.data
    elif name == "Twist":
        for part in ["linear", "angular"]:
            v = getattr(msg, part)
            result[part] = [v.x, v.y, v.z]
    elif name == "Temperatures":
        result.update(bearing_c=msg.bearing_c, ambient_c=msg.ambient_c)
    return result


def observe(case):
    # Before the factory API, the public convenience reader creates its ROS 2
    # decoder internally for each call. Under the new API, configure the reader.
    shared = Factory() if Factory else None
    result = []
    for name in [case["first"], case["second"]]:
        if name is None:
            continue
        with (bundle / "fixtures" / (name + ".mcap")).open("rb") as data:
            options = {} if Factory is None else {"decoder_factories": [Factory() if case["fresh"] else shared]}
            result = [fields(row.ros_msg) for row in read_ros2_messages(make_reader(data, **options))]
    return result


if "--observe-cases" in sys.argv:
    print(json.dumps({"observed": {k:observe(v) for k,v in json.load(sys.stdin)["inputs"].items()}}))
else:
    case = {"first": None, "second": "chatter", "fresh": True}
    first = observe(case)[0]
    print(json.dumps({"case":case,"expected":"std_msgs/msg/String","observed":first["type"]}))
    sys.exit(first["type"] != "std_msgs/msg/String")
