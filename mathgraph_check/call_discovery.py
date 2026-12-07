"""Generate a standalone witness from an explicitly selected trusted Python function."""

import ast
import doctest
import inspect
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def literal(node):
    value = ast.literal_eval(node)
    if json.loads(json.dumps(value, allow_nan=False)) != value:
        raise ValueError("input does not round-trip through JSON")
    return value


def samples(function, name):
    signature = inspect.signature(function)
    parameters = [
        p
        for p in signature.parameters.values()
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
    ]
    for example in doctest.DocTestParser().get_examples(inspect.getdoc(function) or ""):
        try:
            code = ast.parse(example.source)
        except SyntaxError:
            continue
        for call in ast.walk(code):
            if (
                not isinstance(call, ast.Call)
                or not isinstance(call.func, ast.Name)
                or call.func.id != name
            ):
                continue
            args = []
            for argument in call.args:
                try:
                    args.append(literal(argument))
                except (ValueError, TypeError, SyntaxError):
                    break
            keywords = {}
            for item in call.keywords:
                if item.arg is not None:
                    try:
                        keywords[item.arg] = literal(item.value)
                    except (ValueError, TypeError, SyntaxError):
                        pass
            for size in range(len(args), -1, -1):
                for split in range(size, -1, -1):
                    suffix = parameters[split:size]
                    if len(suffix) != size - split or any(
                        p.kind != p.POSITIONAL_OR_KEYWORD for p in suffix
                    ):
                        continue
                    for supplied in (keywords, {}):
                        if any(p.name in supplied for p in suffix):
                            continue
                        named = dict(supplied)
                        named.update(
                            (p.name, v) for p, v in zip(suffix, args[split:size])
                        )
                        try:
                            signature.bind(*args[:split], **named)
                        except TypeError:
                            continue
                        yield example.lineno + 1, {
                            "args": args[:split],
                            "kwargs": named,
                        }


def reference(source, target):
    # The isolated subject interpreter loads only this shipped sibling and the selected project.
    import runpy

    runtime = runpy.run_path(str(Path(__file__).with_name("call_observations.py")))
    fn = runtime["public_function"](source, target)
    if fn is None:
        raise ValueError("function missing from reference")
    seen, cases = set(), {}
    attempts = 0
    for line, sample in samples(fn, target.split(":")[1]):
        key = runtime["canonical"](sample)
        if key in seen:
            continue
        if len(seen) == 64 or len(cases) == 32:
            break
        seen.add(key)
        try:
            attempts += 1
            expected = runtime["observe"](fn, sample)
            if "returned" not in expected:
                continue
            attempts += 1
            if runtime["canonical"](runtime["observe"](fn, sample)) != runtime[
                "canonical"
            ](expected):
                continue
        except (runtime["Unobservable"], RecursionError):
            continue
        cases["doc-{}-{}".format(line, len(cases) + 1)] = {
            "input": sample,
            "expected": expected,
        }
    return {"cases": cases, "reference_calls": attempts}


def discover(args):
    source = Path(args.source_root)
    if source.is_absolute() or ".." in source.parts or args.timeout <= 0:
        raise ValueError("use a project-relative source root and a positive timeout")
    target = args.function
    module, separator, name = target.partition(":")
    if (
        not separator
        or not name.isidentifier()
        or not all(p.isidentifier() for p in module.split("."))
    ):
        raise ValueError("expected a module:public_function")
    claim = args.claim or module + "." + name
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}", claim):
        raise ValueError("invalid claim ID")
    worker = subprocess.run(
        [args.python, "-I", "-B", str(Path(__file__).resolve()), str(source), target],
        cwd=args.root,
        capture_output=True,
        timeout=args.timeout,
    )
    if worker.returncode:
        raise ValueError(
            "reference failed: " + worker.stderr.decode("utf-8", "replace")[-400:]
        )
    result = json.loads(worker.stdout.decode("utf-8"))
    if not result["cases"]:
        return {
            "status": "UNKNOWN",
            "reason": "no repeatable supported call from the reference examples",
            "reference_calls": result["reference_calls"],
        }
    spec = {
        "claim": claim,
        "source": str(source),
        "target": target,
        "cases": result["cases"],
    }
    runtime = (
        Path(__file__).with_name("call_observations.py").read_text(encoding="utf-8")
    )
    # Use an external runtime for replay, including when the subject targets an older Python.
    body = (
        "#!/usr/bin/env python3\n"
        + runtime
        + "\nSPEC = "
        + repr(spec)
        + "\n\nif __name__ == '__main__':\n    try:\n        sys.exit(replay(SPEC, sys.argv[1:]))\n"
        + "    except Exception as error:\n        print(str(error), file=sys.stderr)\n        sys.exit(2)\n"
    )
    output = args.out.absolute()
    with tempfile.NamedTemporaryFile(dir=output.parent) as stream:
        stream.write(body.encode("utf-8"))
        stream.flush()
        os.fchmod(stream.fileno(), 0o755)
        os.link(stream.name, output)
    return {
        "status": "GENERATED",
        "claim": claim,
        "cases": len(result["cases"]),
        "reference_calls": result["reference_calls"],
        "witness": str(output),
    }


if __name__ == "__main__":
    print(json.dumps(reference(*sys.argv[1:]), allow_nan=False))
