"""Run the pinned upstream configuration test bodies plus ordinary use of the new client."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from application import read_series
from public import MakeIterMsgArgs, McapReader, public_inputs, values
from upstream_range_tests import TestMakeIterMsgConfig


def checks():
    outcomes = {}
    with TemporaryDirectory() as tmp:
        paths = public_inputs(Path(tmp))
        with paths[0].open("rb") as stream:
            example = McapReader.make_reader(stream)
            instance = TestMakeIterMsgConfig()
            for name in sorted(k for k in dir(instance) if k.startswith("test_")):
                getattr(instance, name)(example)
                outcomes[name] = True
        baseline = values(read_series(paths, MakeIterMsgArgs(topics=["odometry"])))
        assert [[r[1] for r in group] for group in baseline] == [
            [100, 102, 105, 110],
            [1000, 1002, 1005, 1010],
        ]
        outcomes["multi_record_absolute_filter"] = True
    return outcomes


if __name__ == "__main__":
    print(json.dumps(checks()))
