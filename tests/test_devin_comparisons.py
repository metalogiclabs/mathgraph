import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from mathgraph_check import codex_hook as hook
from mathgraph_check import comparisons as pairs


def plan():
    return {"version": 2, "claim": "rate", "consumer": "Does the column agree with the requirement?",
            "pairs": {"nested": ["rule", "nested"], "direct": ["rule", "direct"]}}


def test_selects_new_counterexample_and_checks_the_independent_answers():
    spec = pairs.load(json.dumps(plan()))
    before = {'"rule"': False, '"nested"': 0, '"direct"': False}
    now = {**before, '"direct"': True}
    report = pairs.compare(spec, before, now)
    assert (report["status"], report["comparison"], report["disagreements"]) == ("CANDIDATE", "direct", 2)
    assert report["new_disagreements"] == 1
    assert report["inputs"] == ["rule", "direct"]
    same = dict.fromkeys(now, True)
    assert pairs.compare(spec, now, same)["status"] == "NO_DISTINCTION_FOUND"
    result = pairs.compare(spec, now, same, dict.fromkeys(now, False))
    assert result["resolved_disagreements"] == 2
    assert (result["status"], result["oracle_misses"]) == ("CANDIDATE", 3)
    assert result["counterexample"]["expected"] is False


@pytest.mark.parametrize("bad", [{}, {'"rule"': 1}, {'"rule"': 1, '"direct"': 2, '"nested"': 3, 'extra': 4}])
def test_missing_or_extra_data_does_not_count_as_agreement(bad):
    spec = pairs.load(json.dumps(plan()))
    good = {k: False for k in spec["inputs"]}
    with pytest.raises(ValueError):
        pairs.compare(spec, good, bad)
    with pytest.raises(ValueError):
        pairs.compare(spec, good, good, bad)


@pytest.mark.parametrize("values", [{}, {"a": [1, 1]}, {"a": [1, 2], "b": [2, 1]}, {" ": [1, 2]}])
def test_invalid_pairs(values):
    with pytest.raises(ValueError):
        pairs.load(json.dumps({**plan(), "pairs": values}))


def test_installed_hook_discovers_then_replays_without_promoting_agreement(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    state = tmp_path / "state"
    source = root / "column"
    source.write_text("old")
    manifest = root / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({"version": 1, "claims": {"rate": "Smoke control is true"},
                      "routes": [{"conclusion": "rate", "inputs": ["column"]}]}))
    path = tmp_path / "pairs.json"
    path.write_text(json.dumps(plan()))
    checker = tmp_path / "observe"
    checker.write_text("""#!/usr/bin/env python3
import json, pathlib, sys
if sys.argv[2:] == ['--observe-cases']:
    inputs = json.load(sys.stdin)['inputs']
    assert len(inputs) == 3
    mode = pathlib.Path('column').read_text()
    values = {k: v == 'nested' and mode == 'broken' for k,v in inputs.items()}
    missing = mode == 'missing' or pathlib.Path('../unavailable').exists()
    print(json.dumps({'observed': {} if missing else values}))
else:
    print(json.dumps({'expected': True, 'observed': True}))
""")
    checker.chmod(0o755)
    hook.adopt(root, state, checker, 4, compare=path)
    action = json.loads((Path(__file__).parents[1] / "plugins/devin/hooks.json").read_text())["PostToolUse"][0]["hooks"][0]
    event = {"hook_event_name": "PostToolUse", "session_id": "test", "tool_name": "edit"}
    def fire(value):
        source.write_text(value)
        result = subprocess.run(["sh", "-c", action["command"]], cwd=root, text=True, check=True,
                    input=json.dumps(event), capture_output=True, env=dict(os.environ,
                    DEVIN_PROJECT_DIR=str(root), MATHGRAPH_DEVIN_STATE=str(state),
                    MATHGRAPH_DEVIN_PYTHON=sys.executable))
        return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "CANDIDATE" in fire("broken")
    assert "UNKNOWN" in fire("missing")
    assert "UNKNOWN" in fire("missing")
    # A transient outage on restoration must retry even with no new edit.
    marker = tmp_path / "unavailable"
    marker.touch()
    assert "UNKNOWN" in fire("old")
    marker.unlink()
    assert "NO_DISTINCTION_FOUND" in fire("old")
    path.write_text("{}")
    assert "UNKNOWN" in fire("broken")


def test_partial_oracle_requires_explicit_scope():
    spec = pairs.load(json.dumps(plan()))
    good = dict.fromkeys(spec["inputs"], False)
    report = pairs.compare(spec, good, good, {'"rule"': False}, allow_partial=True)
    assert report["oracle_checks"] == 1 and report["probed"] == 3
