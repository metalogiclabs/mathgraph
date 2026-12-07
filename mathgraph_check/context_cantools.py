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


def by_name(signals):
    return sorted(signals, key=lambda signal: signal.name)


def reverse_name(signals):
    return sorted(signals, key=lambda signal: signal.name, reverse=True)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def project(database):
    return [{"name": message.name, "frame_id": message.frame_id,
             "signals": [{"name": signal.name, "start": signal.start,
                          "choices": None if signal.choices is None else {
                              str(key): str(value) for key, value in signal.choices.items()}}
                         for signal in message.signals]}
            for message in database.messages]


def collect(root, *, callbacks=False, repository="cantools/cantools"):
    if repository not in {"cantools/cantools", "metalogiclabs/cantools"}:
        raise ValueError("unsupported collector repository")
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
        def local_by_name(signals):
            return sorted(signals, key=lambda signal: signal.name)

        def local_reverse_name(signals):
            return sorted(signals, key=lambda signal: signal.name, reverse=True)

        dimensions.append(("custom_sort_signals", (
            {"sort_signals": by_name}, {"sort_signals": reverse_name})))
        dimensions.append(("local_sort_signals", (
            {"sort_signals": local_by_name}, {"sort_signals": local_reverse_name})))
        dimensions.append(("input_file", (
            {"sort_signals": by_name, "_fixture": "A"},
            {"sort_signals": by_name, "_fixture": "B"})))
    rows = []
    with tempfile.TemporaryDirectory(prefix="mathgraph-context-") as work:
        work = Path(work)
        fixture = work / "reading.dbc"
        fixture.write_text(DBC)
        overlap = work / "overlap.dbc"
        overlap.write_text(DBC.replace("Zulu : 8|8", "Zulu : 0|8"))
        second = work / "second.dbc"
        second.write_text(DBC.replace("Zulu : 8|8", "Zulu : 0|8").replace("Alpha : 0|8", "Alpha : 8|8"))
        for name, options in dimensions:
            path = overlap if name == "strict" else fixture
            def observe(context, cache=None):
                try:
                    supplied = dict(options[context])
                    selected = second if supplied.pop("_fixture", "A") == "B" else path
                    database = cantools.database.load_file(selected, cache_dir=cache, **supplied)
                    result = project(database)
                    if name == "input_file":
                        result = {"definition": result, "decoded": database.decode_message(
                            256, b"\x30\x11" + bytes(6), decode_choices=False)}
                    return {"returned": result}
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
                         "second_fixture_sha256": hashlib.sha256(second.read_bytes()).hexdigest() if name == "input_file" else None,
                         "fresh": fresh, "sequences": sequences})
    if git(root, "rev-parse", "HEAD") != revision or git(root, "status", "--porcelain"):
        raise ValueError("source changed during collection")
    source = root / "src/cantools/database/__init__.py"
    return {"schema": "mathgraph.context-observations.v1", "repository": repository,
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
    parser.add_argument("--revision", required=True)
    parser.add_argument("--repository", default="cantools/cantools", choices=["cantools/cantools", "metalogiclabs/cantools"])
    parser.add_argument("--callbacks", action="store_true")
    args = parser.parse_args()
    if git(args.root.resolve(), "rev-parse", "HEAD") != args.revision:
        raise ValueError("source differs from the requested revision")
    data = collect(args.root, callbacks=args.callbacks, repository=args.repository)
    with args.out.open("x") as target:
        json.dump(data, target, indent=2, allow_nan=False)
        target.write("\n")
    print(json.dumps({"revision": data["revision"], "dimensions": [row["id"] for row in data["dimensions"]]}))
