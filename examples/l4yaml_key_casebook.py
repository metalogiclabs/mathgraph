#!/usr/bin/env python3
"""Witness and finite case generator for L4YAML's Python mapping lookup."""

import json
import os
import sys
from pathlib import Path


def cases():
    examples = {}
    for family, prefix in enumerate(["", "a", "radar", "雪λ"]):
        for variant, suffix in enumerate(["b", "β", "\x00end"]):
            full = prefix + "\x00" + suffix
            pairs = [[prefix, "prefix value"], [full, "full value"]]
            for label, query, expected in [
                ("prefix", prefix, "prefix value"),
                ("full", full, "full value"),
                ("absent", full + "x", None),
            ]:
                examples[f"{family}-{variant}-{label}"] = {
                    "input": {"pairs": pairs, "query": query},
                    "expected": expected,
                }
    return examples


def lookup(binding, case):
    obj = binding.load(json.dumps(dict(case["pairs"]), ensure_ascii=False))
    try:
        return obj[case["query"]].as_str()
    except KeyError:
        return None


def main(args):
    if args == ["--emit-manifest"]:
        inputs = [
            "python/l4yaml/" + name
            for name in (
                "__init__.py",
                "types.py",
                "_ffi.py",
                "compat.py",
                "exceptions.py",
            )
        ]
        print(
            json.dumps(
                {
                    "version": 1,
                    "claims": {
                        "key-identity": "Lookup preserves distinct mapping keys and reports absent keys."
                    },
                    "routes": [
                        {
                            "conclusion": "key-identity",
                            "inputs": [*inputs, "ffi/out/libl4yaml.so"],
                        }
                    ],
                },
                indent=2,
            )
        )
        return 0
    if args == ["--emit-casebook"]:
        print(json.dumps({"version": 1, "claims": {"key-identity": cases()}}, indent=2))
        return 0
    if args not in (["key-identity"], ["key-identity", "--observe-cases"]):
        raise SystemExit("expected --emit-casebook or key-identity [--observe-cases]")
    library = Path.cwd() / "ffi/out/libl4yaml.so"
    package = Path.cwd() / "python/l4yaml/__init__.py"
    if not all(p.is_file() and p.resolve() == p for p in (library, package)):
        raise SystemExit(
            "expected the declared local L4YAML binding and compiled library"
        )
    os.environ["L4YAML_LIB"] = str(library)
    sys.path.insert(0, str(package.parent.parent))
    import l4yaml

    if len(args) == 2:
        inputs = json.load(sys.stdin)["inputs"]
        print(
            json.dumps({"observed": {k: lookup(l4yaml, v) for k, v in inputs.items()}})
        )
        return 0
    case = {"pairs": [["alpha", "plain value"]], "query": "alpha"}
    actual = lookup(l4yaml, case)
    print(json.dumps({"case": case, "expected": "plain value", "observed": actual}))
    return int(actual != "plain value")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
