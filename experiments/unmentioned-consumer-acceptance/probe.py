"""Observe public consumers in a chosen checkout and optionally trace the production calls."""

import json
from pathlib import Path
import sys

from inventory import APIS, public_scenes, sample


def observe(root, requested=None, trace=False):
    root = root.resolve()
    sys.path.insert(0, str(root))
    import more_itertools as m

    assert Path(m.__file__).resolve().is_relative_to(root)
    examples = list(public_scenes())
    result = {}
    cache = {}
    active = set()

    def profiler(frame, event, arg):
        if event != "call":
            return
        code = frame.f_code
        if code not in cache:
            path = Path(code.co_filename)
            cache[code] = (
                path.relative_to(root).as_posix() + ":" + code.co_qualname.split(".")[0]
                if path.is_relative_to(root / "more_itertools")
                else None
            )
        if cache[code]:
            active.add(cache[code])

    if requested is None:
        requested = {
            f"{api}.{i}": [api, i] for api in APIS for i in range(len(examples))
        }
    for key, (api, i) in requested.items():
        active.clear()
        if trace:
            sys.setprofile(profiler)
        try:
            value = sample(m, api, examples[i])
        finally:
            sys.setprofile(None)
        result[key] = (
            {"input": [api, i], "expected": value, "visited": sorted(active)}
            if trace
            else value
        )
    return result


if __name__ == "__main__":
    mode = sys.argv[1]
    root = Path(sys.argv[2])
    if mode == "trace":
        print(json.dumps(observe(root, trace=True), sort_keys=True))
    else:
        print(
            json.dumps(
                {"observed": observe(root, json.load(sys.stdin)["inputs"])},
                sort_keys=True,
            )
        )
