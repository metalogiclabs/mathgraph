"""Caller observations for Py_ssize_t overflow in numeric_range."""
import json
import sys

from more_itertools import numeric_range


def observe(operation):
    try:
        return operation()
    except OverflowError:
        return "OverflowError"


def lookup(factory, stop):
    return {factory(stop): "found"}[factory(stop)]


stop = sys.maxsize + 1
print(json.dumps({
    "equality": observe(lambda: numeric_range(stop) == numeric_range(stop)),
    "lookup": observe(lambda: lookup(numeric_range, stop)),
    "builtin_control": lookup(range, stop),
    "small_control": lookup(numeric_range, 3),
}))
