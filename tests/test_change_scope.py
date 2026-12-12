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
