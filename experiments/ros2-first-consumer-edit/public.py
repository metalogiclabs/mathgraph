"""Public adapter for ROS recordings, their reader, and reusable option values."""

from mcap.writer import CompressionType, Writer
from robo_orchard_lab.dataset.experimental.mcap.reader import (
    MakeIterMsgArgs,
    McapReader,
)


def bag(path, records):
    with path.open("wb") as stream:
        w = Writer(stream, compression=CompressionType.NONE)
        w.start()
        channels = {}
        for topic, ts, payload in records:
            if topic not in channels:
                channels[topic] = w.register_channel(topic, "raw", 0)
            w.add_message(channels[topic], ts, payload, ts)
        w.finish()


def public_inputs(directory):
    paths = []
    for i, origin in enumerate((100, 1000)):
        path = directory / f"input-{i}.mcap"
        bag(
            path,
            [("odometry", origin + t, bytes([j])) for j, t in enumerate((0, 2, 5, 10))],
        )
        paths.append(path)
    return paths


def values(rows):
    return [
        [(r.channel.topic, r.message.log_time, r.message.data.hex()) for r in group]
        for group in rows
    ]


def options():
    return MakeIterMsgArgs(start_offset=1, duration=6)


def single_read(path, cfg):
    """Pinned supplier behavior, evaluated outside the new client on a fresh config."""
    with path.open("rb") as stream:
        return values([McapReader.make_reader(stream).iter_messages(cfg)])[0]
