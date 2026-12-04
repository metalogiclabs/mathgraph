"""Derive keyword call obligations from literal examples and an old public signature."""

import ast
from collections.abc import Iterator
from copy import deepcopy
import doctest
import importlib
import inspect
from itertools import islice
import json
from pathlib import Path
import sys


class Unobservable(ValueError):
    pass


def literal(node):
    value = ast.literal_eval(node)
    # Restrict inputs to literals that retain their Python types in the JSON casebook.
    if json.loads(json.dumps(value, allow_nan=False)) != value or isinstance(
        value, tuple
    ):
        raise ValueError("not a round-trippable input")
    return value


def forms(function, args, keywords):
    signature = inspect.signature(function)
    positional = [
        p
        for p in signature.parameters.values()
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
    ]
    for split in range(len(args), -1, -1):
        named = dict(keywords)
        if split < len(args):
            converted = positional[split : len(args)]
            if len(converted) != len(args) - split or any(
                p.kind != p.POSITIONAL_OR_KEYWORD or p.name in named for p in converted
            ):
                continue
            named.update((p.name, v) for p, v in zip(converted, args[split:]))
        try:
            signature.bind(*args[:split], **named)
        except TypeError:
            continue
        yield {"args": args[:split], "kwargs": named}


def observable(value):
    if isinstance(value, Iterator):
        values = list(islice(value, 101))
        if len(values) > 100:
            raise Unobservable("iterator exceeds the 100-item observation")
        return {"iteration": [observable(v) for v in values]}
    if isinstance(value, tuple):
        return {"tuple": [observable(v) for v in value]}
    if isinstance(value, list):
        return [observable(v) for v in value]
    if type(value) in (bool, int, str, type(None)):
        return value
    raise Unobservable("unsupported output type: " + type(value).__name__)


def observe(function, sample):
    a, k = deepcopy((sample["args"], sample["kwargs"]))
    try:
        return {"returned": observable(function(*a, **k))}
    except Unobservable:
        raise
    except Exception as exc:
        return {"raised": type(exc).__name__, "detail": str(exc)}


def discover(function, public_name):
    cases = {}
    seen = set()
    for example in doctest.DocTestParser().get_examples(inspect.getdoc(function) or ""):
        for call in ast.walk(ast.parse(example.source)):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                continue
            if call.func.id != public_name or any(k.arg is None for k in call.keywords):
                continue
            try:
                args = [literal(node) for node in call.args]
                kwargs = {k.arg: literal(k.value) for k in call.keywords}
                expected = observe(function, {"args": args, "kwargs": kwargs})
            except (TypeError, ValueError, SyntaxError):
                continue
            if "returned" not in expected:
                continue
            for sample in forms(function, args, kwargs):
                key = json.dumps(sample, sort_keys=True)
                if key in seen:
                    continue
                try:
                    old_value = observe(function, sample)
                except Unobservable:
                    continue
                if json.dumps(old_value, sort_keys=True) == json.dumps(
                    expected, sort_keys=True
                ):
                    seen.add(key)
                    label = f"doc-line-{example.lineno + 1}-case-{len(cases) + 1}"
                    cases[label] = {"input": sample, "expected": expected}
    return cases


def main():
    mode, root, module, symbol, *_ = sys.argv[1:]
    root = Path(root).resolve()
    sys.path.insert(0, str(root))
    package = importlib.import_module(module)
    assert Path(package.__file__).resolve().is_relative_to(root)
    function = getattr(package, symbol, None)
    if mode == "discover":
        print(json.dumps(discover(function, symbol)))
    elif mode == "observe":
        inputs = json.load(sys.stdin)["inputs"]
        if not hasattr(package, symbol):
            values = {
                key: {"raised": "AttributeError", "detail": symbol} for key in inputs
            }
        else:
            values = {key: observe(function, value) for key, value in inputs.items()}
        print(json.dumps({"observed": values}))
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    main()
