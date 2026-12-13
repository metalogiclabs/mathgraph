#!/usr/bin/env python3
"""Offline historical replay. Use a trusted local pypa/packaging clone."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

FIXES = {
    "copy": "a03bde12d560b16b175c336c373040347773ce03",
    "parse": "5a7d3386d2777180a381eb947f21293124ce8df5",
    "tags": "cf2cdf099375f7e208168cd2d8880699aeef0583",
}


def cases(name):
    if name == "copy":
        return "Which versions remain eligible after copying a requirement?", {
            f"{op} {flag} {mode}": [["original", op, flag], [mode, op, flag]]
            for op in (">=1", "<3", "!=2") for flag in (None, False, True)
            for mode in ("copy", "deepcopy", "pickle")}
    if name == "parse":
        return "Do standalone and embedded version constraints parse alike?", {
            repr(s): [["standalone", s], ["embedded", s]]
            for first in ("===foo", "==1", ">=1") for op in (">=", "!=")
            for gap in ("", " ") for space in ("", " ")
            for s in [first + "," + gap + op + space + "1"]}
    return "Does ABI order change the set of eligible wheels?", {
        abi: [[abi, "none"], ["none", abi]] for abi in ("cp316", "cp316t")}


def observe(name, args):
    from packaging.requirements import InvalidRequirement, Requirement
    from packaging.specifiers import Specifier, SpecifierSet
    from packaging.tags import cpython_tags
    if name == "copy":
        import copy
        import pickle
        mode, op, flag = args
        req = Requirement("demo")
        req.specifier = SpecifierSet([Specifier(op, prereleases=flag)])
        if mode == "pickle":
            req = pickle.loads(pickle.dumps(req))
        elif mode != "original":
            req = getattr(copy, mode)(req)
        return list(req.specifier.filter(["1.1rc1", "1.1", "2"]))
    if name == "parse":
        mode, spec = args
        try:
            return str(SpecifierSet(spec) if mode == "standalone"
                       else Requirement("demo" + spec).specifier)
        except InvalidRequirement:
            return {"rejected": True}
    return sorted({str(t) for t in cpython_tags((3, 16), args, ["platform"])})


def witness(name):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path.cwd() / "src"))
    if sys.argv[2:] == ["--observe-cases"]:
        print(json.dumps({"observed": {k: observe(name, x)
                          for k, x in json.load(sys.stdin)["inputs"].items()}}))
        return
    from packaging.requirements import Requirement
    from packaging.tags import cpython_tags
    ok = ("2" in Requirement("demo>=1").specifier and
          bool(list(cpython_tags((3, 16), ["cp316"], ["platform"]))))
    print(json.dumps(dict(expected=True, observed=ok)))
    sys.exit(int(not ok))


def replay(repo, folder, name, fix):
    from mathgraph_check import codex_hook as hook
    folder.mkdir()
    root = folder / "subject"
    manifest = root / hook.MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps(dict(version=1, claims={name: "Basic requirement and tag smoke"},
        routes=[dict(conclusion=name, inputs=["src/packaging/"])])))
    consumer, pairs = cases(name)
    plan = folder / "plan"
    plan.write_text(json.dumps(dict(version=2, claim=name, consumer=consumer, pairs=pairs)))
    state = folder / "state"
    checker = folder / "witness"
    shutil.copyfile(__file__, checker)
    checker.chmod(0o700)
    command = hook.read_json(Path("plugins/devin/hooks.json"))["PostToolUse"][0]["hooks"][0]["command"]
    env = dict(os.environ, PATH=str(Path(sys.executable).parent) + ":" + os.environ["PATH"],
               MATHGRAPH_DEVIN_PYTHON=sys.executable, MATHGRAPH_DEVIN_STATE=str(state),
               MATHGRAPH_DEVIN_DEFER="0")
    event = dict(session_id=name, cwd=str(root), hook_event_name="PostToolUse", tool_name="edit")
    reports = []
    for i, ref in enumerate([fix + "^", fix] * 2):
        data = subprocess.check_output(["git", "-C", repo, "archive", ref, "src/packaging"])
        if i:
            shutil.rmtree(root / "src")
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            archive.extractall(root, filter="data")
        if not i:
            hook.adopt(root, state, checker, 10, discover=plan)
        raw = subprocess.check_output(["sh", "-c", command], cwd=root, env=env,
                                      input=json.dumps(event).encode())
        context = json.loads(raw)["hookSpecificOutput"]["additionalContext"]
        rows = hook.history.read_session(state, name)
        receipt = rows[-1]["receipt"]
        report = receipt["discovery"]
        want = "CANDIDATE" if i % 2 == 0 else "NO_DISTINCTION_FOUND"
        if (len(rows) != i+1 or report["status"] != want or want not in context
                or receipt["results"][name]["status"] != "PASS"):
            raise RuntimeError(receipt)
        reports.append(report)
    if reports[:2] != reports[2:]:
        raise RuntimeError("unstable comparisons")
    print(json.dumps(dict(fix=fix, before=reports[0], after=reports[1],
                          receipts=[r["id"] for r in rows])))


if __name__ == "__main__":
    if sys.argv[1] in FIXES:
        witness(sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as temp:
            for kind, revision in FIXES.items():
                replay(sys.argv[1], Path(temp) / kind, kind, revision)
