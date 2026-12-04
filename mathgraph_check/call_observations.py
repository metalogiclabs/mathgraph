"""Standalone runtime copied into a reviewed Python public-call witness."""

import copy
import importlib
from importlib.machinery import PathFinder, SourceFileLoader
import itertools
import json
import math
import sys
from collections.abc import Iterator
from pathlib import Path


class Unobservable(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


class CurrentSourceLoader(SourceFileLoader):
    def get_code(self, fullname):
        return self.source_to_code(self.get_data(self.path), self.path)


class CurrentSourceFinder:
    """Rapid edits can preserve both timestamps and lengths used by Python bytecode caches."""

    def __init__(self, root):
        self.root = root

    def find_spec(self, fullname, path=None, target=None):
        spec = PathFinder.find_spec(fullname, path, target)
        if spec is None or not isinstance(spec.loader, SourceFileLoader):
            return None
        try:
            Path(spec.origin).resolve().relative_to(self.root)
        except ValueError:
            return None
        spec.loader = CurrentSourceLoader(fullname, spec.origin)
        return spec


def public_function(source, target):
    root = Path.cwd().resolve()
    path = (root / source).resolve()
    path.relative_to(root)
    sys.path.insert(0, str(path))
    sys.meta_path.insert(0, CurrentSourceFinder(path))
    module, name = target.split(":")
    package = importlib.import_module(module)
    Path(package.__file__).resolve().relative_to(path)
    return getattr(package, name, None)


def record(value, budget):
    budget[0] -= 1
    if budget[0] < 0:
        raise Unobservable("result exceeds 1024 observed values")
    if type(value) in (str, int, bool, type(None)):
        return value
    if type(value) is float and math.isfinite(value):
        return {"float_hex": value.hex()}
    if type(value) in (list, tuple):
        return {type(value).__name__: [record(v, budget) for v in value]}
    if type(value) is dict and all(type(k) is str for k in value):
        return {"dict": [[k, record(v, budget)] for k, v in value.items()]}
    if isinstance(value, Iterator):
        items = list(itertools.islice(value, 101))
        if len(items) > 100:
            raise Unobservable("iterator exceeds 100 items")
        return {"iterator": [record(v, budget) for v in items]}
    raise Unobservable("unsupported result: " + type(value).__name__)


def observe(fn, sample):
    if fn is None:
        return {"missing": True}
    args, kwargs = copy.deepcopy((sample["args"], sample["kwargs"]))
    try:
        return {"returned": record(fn(*args, **kwargs), [1024])}
    except (Unobservable, RecursionError):
        raise
    except Exception as error:
        return {"raised": type(error).__name__}


def replay(spec, argv):
    claim, cases = spec["claim"], spec["cases"]
    if argv == ["--casebook"]:
        print(canonical({"version": 1, "claims": {claim: cases}}))
        return 0
    observer = argv == [claim, "--observe-cases"]
    if argv not in ([], [claim]) and not observer:
        raise ValueError("unexpected claim or operation")
    fn = public_function(spec["source"], spec["target"])
    if observer:
        inputs = json.load(sys.stdin)["inputs"]
        print(canonical({"observed": {n: observe(fn, x) for n, x in inputs.items()}}))
        return 0
    inputs = {n: c["input"] for n, c in cases.items()}
    expected = {n: c["expected"] for n, c in cases.items()}
    actual = {n: observe(fn, x) for n, x in inputs.items()}
    print(canonical({"case": inputs, "expected": expected, "observed": actual}))
    return int(canonical(expected) != canonical(actual))
