"""Local native transfer probe; use only with an explicitly selected trusted checkout."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import inspect
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile


DBC = '''VERSION "1"
NS_ :
BS_:
BU_: ECU
BO_ 256 Reading: 8 ECU
 SG_ Zulu : 8|8@1+ (1,0) [0|255] "" ECU
 SG_ Alpha : 0|8@1+ (1,0) [0|255] "" ECU
VAL_ 256 Alpha 0 "Reading_Off" 1 "Reading_On";
'''


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def project(database):
    return [{"name": message.name, "frame_id": message.frame_id,
             "signals": [{"name": signal.name, "start": signal.start,
                          "choices": None if signal.choices is None else {
                              str(key): str(value) for key, value in signal.choices.items()}}
                         for signal in message.signals]}
            for message in database.messages]


def collect(root, *, callbacks=False):
    root = root.resolve()
    revision = git(root, "rev-parse", "HEAD")
    if git(root, "status", "--porcelain"):
        raise ValueError("select a clean committed subject")
    sys.path.insert(0, str(root / "src"))
    import cantools
    import diskcache
    if not Path(cantools.__file__).resolve().is_relative_to(root):
        raise ValueError("import does not name the selected checkout")
    if not cantools.database._DISKCACHE_AVAILABLE:
        raise ValueError("diskcache support is unavailable")
    # None otherwise falls back to this environment variable in load_file.
    os.environ.pop("CANTOOLS_CACHE_DIR", None)
    signature = inspect.signature(cantools.database.load_file)
    dimensions = [(name, ({name: False}, {name: True}))
                  for name, parameter in signature.parameters.items()
                  if type(parameter.default) is bool]
    dimensions.append(("sort_signals", ({}, {"sort_signals": None})))
    if callbacks:
        # Added only in the separately recorded, source-guided follow-up.
        def by_name(signals):
            return sorted(signals, key=lambda signal: signal.name)

        def reverse_name(signals):
            return sorted(signals, key=lambda signal: signal.name, reverse=True)

        dimensions.append(("custom_sort_signals", (
            {"sort_signals": by_name}, {"sort_signals": reverse_name})))
    rows = []
    with tempfile.TemporaryDirectory(prefix="mathgraph-context-") as work:
        work = Path(work)
        fixture = work / "reading.dbc"
        fixture.write_text(DBC)
        overlap = work / "overlap.dbc"
        overlap.write_text(DBC.replace("Zulu : 8|8", "Zulu : 0|8"))
        for name, options in dimensions:
            path = overlap if name == "strict" else fixture
            def observe(context, cache=None):
                try:
                    return {"returned": project(cantools.database.load_file(
                        path, cache_dir=cache, **options[context]))}
                except Exception as exc:
                    # The exception class, not a random temporary filename, is public here.
                    return {"raised": type(exc).__name__}
            fresh = {context: [observe(index), observe(index)]
                     for index, context in enumerate(("A", "B"))}
            sequences = {}
            for order in ("ABA", "BAB", "AAA", "BBB"):
                cache_path = str(work / (name + "-" + order))
                with diskcache.Cache(cache_path) as cache:
                    cache.stats(enable=True, reset=True)
                actual = [observe(0 if context == "A" else 1, cache_path) for context in order]
                with diskcache.Cache(cache_path) as cache:
                    hits, misses = cache.stats()
                sequences[order] = {"observed": actual, "cache_hits": hits, "cache_misses": misses}
            rows.append({"id": name, "contexts": [{key: (value.__name__ if callable(value) else value)
                         for key, value in option.items()} for option in options],
                         "fixture_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "fresh": fresh, "sequences": sequences})
    if git(root, "rev-parse", "HEAD") != revision or git(root, "status", "--porcelain"):
        raise ValueError("source changed during collection")
    source = root / "src/cantools/database/__init__.py"
    return {"schema": "mathgraph.context-observations.v1", "repository": "cantools/cantools",
            "revision": revision, "source_tree": git(root, "rev-parse", "HEAD^{tree}"),
            "entrypoint_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "runtime": {"python": platform.python_version(),
                        "packages": {name: importlib.metadata.version(name) for name in
                                     ("cantools", "diskcache", "bitstruct", "textparser", "python-can")}},
            "contract_source": "src/cantools/database/__init__.py:load_file docstring; src/cantools/database/__init__.py:load_string docstring",
            "projection": "message identity, public signal order, start bits and enum labels; exception class",
            "selection": "targeted transfer; initial Boolean/default/disabled panel; callback panel is source-guided" if callbacks else "initial prospectively specified panel",
            "dimensions": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--callbacks", action="store_true")
    args = parser.parse_args()
    data = collect(args.root, callbacks=args.callbacks)
    with args.out.open("x") as target:
        json.dump(data, target, indent=2, allow_nan=False)
        target.write("\n")
    print(json.dumps({"revision": data["revision"], "dimensions": [row["id"] for row in data["dimensions"]]}))
