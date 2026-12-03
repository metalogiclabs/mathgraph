"""Construct arguments to a consumer using the actual compiled L4YAML binding."""
import json
import os
from pathlib import Path

os.environ["L4YAML_LIB"] = str(Path(__file__).resolve().parent/"libl4yaml.so")
import l4yaml

class Series:
    """A native sequence adapter whose integer index origin belongs to the supplier."""
    def __init__(self, labels, index_origin):
        self.index_origin = index_origin
        self._values = l4yaml.load(json.dumps(labels))
    def __getitem__(self, index):
        native = index-self.index_origin
        if native < 0 or native >= len(self._values.as_list()):
            raise IndexError(index)
        return self._values[native]

def invoke(consumer, task, row):
    if task=="positions":
        return consumer.convert(Series(row["labels"],row["origin"]),row["position"])
    if task=="counters":
        return consumer.convert(l4yaml.load(json.dumps(row["text"])))
    if task=="ticks":
        stamp=l4yaml.load(json.dumps(str(row["nanoseconds"])))
        return consumer.convert(stamp,row["period"])
    if task=="frames":
        return consumer.convert(l4yaml.load(json.dumps(row["records"])),row["indices"])
    raise ValueError(task)
