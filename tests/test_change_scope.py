import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from mathgraph_check import assurance_history, change_scope, codex_hook as hook, task


def contract():
    return dict(version=1, authority="Owner, exception 3", domain={"bits": 2},
                baseline={x: 0 for x in ("00", "01", "10", "11")}, changes={"11": 1},
                context={"retain": "Consumer requires both flags.", "extend": "New path handles 11."})


def plan():
    return dict(version=1, objective="Require both flags", claims={
        "retain": dict(role="preserve", prompts=[38, 68], action="Restore the guard"),
        "extend": dict(role="achieve", prompts=[28], action="Implement the exception")})


@pytest.mark.parametrize("bad", [
    {"changes": {"11": 0}}, {"changes": {"x": 1}}, {"authority": ""},
    {"domain": {"bits": True}}, {"baseline": {}}, {"changes": {}}, {"context": {}},
    {"domain": {"cases": {"a": True, "b": True}}}])
def test_reject_unfounded_regions(bad):
    with pytest.raises(ValueError):
        change_scope.compile_scope(json.dumps(contract() | bad), plan())


def test_counterfactuals():
    assert change_scope.boundary(["11"], lambda x: x == "10", lambda x: 0) == {"01": 0}
    assert change_scope.boundary(["11"], lambda x: None, lambda x: 0) == {}


def test_installed_scope_lifecycle(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    rules = project / "rules"
    rules.write_text("[]")
    manifest = project / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(json.dumps(dict(version=1, claims={"extend": "Add", "retain": "Keep"},
        routes=[dict(conclusion=k, inputs=["rules"]) for k in plan()["claims"]])))
    scope, spec, checker, state = (tmp_path / k for k in ("scope", "task", "check", "state"))
    spec.write_text(json.dumps(plan()))
    checker.write_text("""#!/usr/bin/env python3
import json, sys
if len(sys.argv) == 2:
    print(json.dumps(dict(expected=True, observed=True)))
else:
    rules = json.load(open("rules"))
    print(json.dumps(dict(observed={k:int(v in rules) for k,v in json.load(sys.stdin)["inputs"].items()})))
""")
    checker.chmod(0o700)
    scope.write_text(json.dumps(contract() | {"baseline": contract()["baseline"] | {"11": 2}}))
    with pytest.raises(ValueError, match="reviewed baseline"):
        hook.adopt(project, state, checker, 4, task_file=spec, scope=scope)
    scope.write_text(json.dumps(contract()))
    subprocess.run([sys.executable, "-I", "-m", "mathgraph_check.codex_hook", "adopt",
                    "--state", state, "--root", project, "--checker", checker,
                    "--scope", scope, "--task", spec], check=True)
    command = hook.read_json(Path("plugins/devin/hooks.json"))["PostToolUse"][0]["hooks"][0]["command"]
    def fire():
        event = dict(session_id="scope", cwd=str(project), hook_event_name="PostToolUse", tool_name="edit")
        env = dict(os.environ, MATHGRAPH_DEVIN_STATE=str(state), MATHGRAPH_DEVIN_DEFER="0",
                   MATHGRAPH_DEVIN_PYTHON=sys.executable)
        return subprocess.check_output(["sh", "-c", command], cwd=project, input=json.dumps(event),
                                       text=True, env=env)
    assert "Implement the exception" in fire()
    rules.write_text('["11","10"]')
    failure = fire()
    assert "withdrawn" in failure and "Restore the guard" in failure and "Consumer requires both" in failure and "10" in failure
    for candidate in ('["11"]', '["11","11"]'):
        rules.write_text(candidate)
        assert "READY_FOR_REVIEW" in fire()
    rules.write_text("[]")
    assert "withdrawn" in fire()
    rules.write_text('["11"]')
    assert "READY_FOR_REVIEW" in fire()
    scope.write_text("{}")
    assert "UNKNOWN" in fire()
    assert len(assurance_history.read_session(state, "scope")) == 7


def test_discovery_is_not_authority(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    policy = project / "policy"
    policy.write_text("7")
    manifest = project / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(json.dumps(dict(version=1, claims={"public": "Examples"},
        routes=[dict(conclusion="public", inputs=["policy"])])))
    checker = tmp_path / "check"
    checker.write_text("""#!/usr/bin/env python3
import json, sys
if len(sys.argv) == 2:
    print(json.dumps(dict(expected=1, observed=1)))
else:
    value = int(open("policy").read())
    data = {k:value if x=="ABC" else len(x) for k,x in json.load(sys.stdin)["inputs"].items()}
    print(json.dumps(dict(observed=data)))
""")
    checker.chmod(0o700)
    spec = tmp_path / "plan"
    spec.write_text(json.dumps(dict(version=1, claim="public", domain={"subsets":"ABC"},
                                    anchors={"A":1,"B":1,"C":1,"AB":2})))
    state = tmp_path / "state"
    subprocess.run([sys.executable, "-I", "-m", "mathgraph_check.codex_hook", "adopt",
                    "--state", state, "--root", project, "--checker", checker,
                    "--discover", spec], check=True)
    event = dict(session_id="discover", cwd=str(project), hook_event_name="PostToolUse", tool_name="edit")
    receipt = hook.inspect_edit(state, event)
    assert receipt["discovery"]["input"] == "ABC"
    assert receipt["discovery"]["predictions"] == {"sum": 3}
    assert hook.replay_status(receipt) == 0
    assert "Advisory only" in str(hook.contextualize(receipt))
    assert hook.inspect_edit(state, event) is None
    policy.write_text("missing")
    assert hook.inspect_edit(state, event)["discovery"]["status"] == "UNKNOWN"
    policy.write_text("3")
    assert hook.inspect_edit(state, event)["discovery"]["status"] == "NO_DISTINCTION_FOUND"
    spec.write_text("{}")
    assert hook.replay_status(hook.inspect_edit(state, event)) == 2


def test_ambiguity_and_unsupported_patterns():
    from mathgraph_check import discovery
    doc = dict(version=1, claim="x", domain={"subsets":"ABC"}, anchors={"A":1,"B":1,"C":1})
    plan, inputs = discovery.load(json.dumps(doc), {"x": "example"})
    plan["inputs"] = inputs
    now = {s: len(s) for s in inputs}
    report = discovery.analyze(plan, now)
    assert report["input"] == "AB" and len(set(report["predictions"].values())) == 3
    plan["anchors"]["AB"] = now["AB"] = 9
    assert discovery.analyze(plan, now)["status"] == "UNKNOWN"
    with pytest.raises(ValueError):
        discovery.load(json.dumps(doc | {"domain":{"subsets":"ABCA"}}), {"x": "example"})


def test_one_bit_collapse():
    from mathgraph_check import discovery
    plan = dict(domain={"bits":2}, anchors={"11":2}, before={"11":1,"01":0,"10":0},
                inputs=["01","10","11"])
    assert discovery.analyze(plan, {"11":2,"01":2,"10":0})["input"] == "01"
    assert discovery.analyze(plan, {"11":2,"01":0,"10":0})["status"] == "NO_DISTINCTION_FOUND"


def test_generic_example_cannot_hide_more_specific_counterexample():
    from mathgraph_check import discovery
    plan = dict(domain={"bits":3}, anchors={"111":2,"001":2,"011":0},
                before={format(n,"03b"):int(n==7) for n in range(8)})
    now = dict(plan["before"], **plan["anchors"])
    now["101"] = 2
    assert discovery.analyze(plan, now)["status"] == "UNASSESSED"
    plan["anchors"].pop("011")
    plan["anchors"]["010"] = 0
    now["011"] = 2
    assert discovery.analyze(plan, now)["input"] == "011"


def test_pre_edit_public_check_is_opt_in(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "value").write_text("ok")
    manifest = root / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(json.dumps(dict(version=1, claims={"public":"Read value"},
        routes=[dict(conclusion="public", inputs=["value"])])))
    checker = tmp_path / "checker"
    checker.write_text("""#!/bin/sh
echo '{"expected":1,"observed":1}'
""")
    checker.chmod(0o700)
    for enabled in (True, False):
        state = tmp_path / str(enabled)
        hook.adopt(root, state, checker, 4, initial_check=enabled)
        for sid in ("first", "second"):
            event = dict(session_id=sid, cwd=str(root), hook_event_name="PostToolUse", tool_name="exec")
            result = hook.inspect_edit(state, event)
            assert bool(result) == enabled
            assert hook.inspect_edit(state, event) is None
