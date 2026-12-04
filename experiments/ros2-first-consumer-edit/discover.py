"""Select newly introduced public operations accepting a collection and its reusable options."""

import ast
import importlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from public import MakeIterMsgArgs, options, public_inputs, single_read, values


def candidates(source):
    result = []
    for fn in ast.parse(source.read_text()).body:
        if not isinstance(fn, ast.FunctionDef) or fn.name.startswith("_"):
            continue
        args = fn.args.args
        annotations = [ast.unparse(a.annotation) if a.annotation else "" for a in args]
        if (
            "Sequence[Path]" in annotations
            and MakeIterMsgArgs.__name__ in annotations
            and len(args) == 2
        ):
            result.append(
                (
                    fn.name,
                    args[annotations.index("Sequence[Path]")].arg,
                    args[annotations.index(MakeIterMsgArgs.__name__)].arg,
                )
            )
    return result


def project(fn, path_arg, cfg_arg, paths, cfg):
    return values(fn(**{path_arg: paths, cfg_arg: cfg}))


def observe_module(root, relative):
    path = (root / relative).resolve()
    module = ".".join(path.relative_to(root).with_suffix("").parts)
    found = candidates(path)
    observed = {}
    if not found:
        return observed
    mod = importlib.import_module(module)
    with TemporaryDirectory() as tmp:
        paths = public_inputs(Path(tmp))
        for name, path_arg, cfg_arg in found:
            fn = getattr(mod, name)

            cfg = options()
            before = cfg.model_dump()
            expected = [single_read(p, options()) for p in paths]
            actual = project(fn, path_arg, cfg_arg, paths, cfg)
            node = next(
                n
                for n in ast.parse(path.read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == name
            )
            calls = [
                {"method": c.func.attr, "line": c.lineno}
                for c in ast.walk(node)
                if isinstance(c, ast.Call)
                and isinstance(c.func, ast.Attribute)
                and any(isinstance(a, ast.Name) and a.id == cfg_arg for a in c.args)
            ]
            observed[module + "." + name] = {
                "site": {
                    "file": relative,
                    "line": node.lineno,
                    "calls_with_options": calls,
                },
                "expected": {"rows": expected, "options": before},
                "actual": {"rows": actual, "options": cfg.model_dump()},
            }
    return observed


def observe():
    root = Path(__file__).resolve().parent
    observed = {}
    for path in json.loads((root / "changed-modules.json").read_text()):
        observed.update(observe_module(root, path))
    return observed


if __name__ == "__main__":
    data = observe()
    if "--observe-cases" in sys.argv:
        requested = json.load(sys.stdin)["inputs"]
        print(
            json.dumps(
                {"observed": {k: data[v]["actual"] for k, v in requested.items()}}
            )
        )
    else:
        print(json.dumps(data, indent=2))
