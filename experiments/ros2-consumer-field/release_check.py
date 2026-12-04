"""Compare published MCAP decoding to separately decoded, unchanged ROS bag bytes."""
import hashlib
from importlib.metadata import version
import json
import sqlite3
from pathlib import Path
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
from rosbags.typesys import Stores, get_typestore

base = Path(__file__).resolve().parent / "independent"
reference = get_typestore(Stores.ROS2_ELOQUENT)


def view(row):
    typename = getattr(row, "__msgtype__", None) or row._type.replace("/", "/msg/")
    if typename == "std_msgs/msg/String":
        return [typename, row.data]
    if typename == "geometry_msgs/msg/Twist":
        return [typename, [row.linear.x, row.linear.y, row.linear.z],
                [row.angular.x, row.angular.y, row.angular.z]]
    raise ValueError(typename)


def run(fresh):
    factory = DecoderFactory()
    observed = []
    for name, topic in [("chatter","/chatter"),("eloquent-twist","/turtle1/cmd_vel")]:
        with sqlite3.connect(f"file:{base/name}.db3?mode=ro", uri=True) as db:
            original = db.execute(
                "select t.type,m.timestamp,m.data from messages m join topics t on t.id=m.topic_id "
                "where t.name=? order by m.timestamp", (topic,)).fetchall()
        factory = DecoderFactory() if fresh else factory
        with (base/name/(name+".mcap")).open("rb") as stream:
            records = list(make_reader(stream,decoder_factories=[factory]).iter_decoded_messages())
        assert len(records) == len(original)
        for (schema,channel,raw,decoded), (typename,t,payload) in zip(records,original):
            assert channel.topic == topic and schema.name == typename and schema.id == 1
            assert raw.data == payload and raw.log_time == t
            expected = view(reference.deserialize_cdr(payload, typename))
            value = view(decoded)
            observed.append({"recording":name,"time_ns":t,"schema":schema.name,"schema_id":schema.id,
                "payload_sha256":hashlib.sha256(payload).hexdigest(),"expected":expected,
                "observed":value,"correct":expected==value})
    return observed


if __name__ == "__main__":
    print(json.dumps({"shared":run(False),"per_file":run(True)},indent=2))
