"""Small complete example of a migration with a protected old interface."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from mathgraph_check import assurance_client, assurance_history, codex_hook as hook, task


@pytest.fixture
def subject(tmp_path):
    root = tmp_path / "subject"
    root.mkdir()
    manifest = root / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(json.dumps({
        "version": 1,
        "claims": {"old": "Keep the old label", "new": "Expose the new label"},
        "routes": [{"conclusion": name, "inputs": ["labels"]} for name in ("old", "new")],
    }))
    labels = root / "labels"
    labels.write_text("old")
    checker = tmp_path / "check"
    checker.write_text("""#!/usr/bin/env python3
import json,sys,pathlib
items = pathlib.Path('labels').read_text().split()
if 'unavailable' in items: sys.exit(2)
matched = sys.argv[1] in items
print(json.dumps({'expected': 'drift' not in items, 'observed': matched}))
sys.exit(int(matched != ('drift' not in items)))
""")
    checker.chmod(0o755)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"version": 1, "objective": "Support both labels", "claims": {
        "old": {"role": "preserve", "prompts": [80], "action": "Restore old label"},
        "new": {"role": "achieve", "prompts": [28, 77], "action": "Include new label"},
    }}))
    return root, tmp_path / "state", checker, plan


def enroll(subject):
    root, state, checker, plan = subject
    return hook.adopt(root, state, checker, 4, task_file=plan)


def event(subject, kind="PostToolUse"):
    return dict(cwd=str(subject[0]), hook_event_name=kind, session_id="trial", tool_name="edit")


def test_separate_admission_and_local_boundary(subject):
    root, state, checker, plan = subject
    with pytest.raises(ValueError, match="baseline did not pass"):
        hook.adopt(root, state, checker, 4)
    result = enroll(subject)
    assert result["baseline"] == {"new": "FAIL", "old": "PASS"}
    assert result["task"]["unassessed_prompts"] == 101
    with pytest.raises(ValueError, match="local only"):
        assurance_client.collect(state)
    for text in ["new", "old new", "unavailable"]:
        (root / "labels").write_text(text)
        with pytest.raises(ValueError, match="requires a reproduced"):
            enroll(subject)
    assert hook.read_json(state / "adoption.json")["id"] == result["adoption"]


@pytest.mark.parametrize("ids", [[], [105], [True], [17, 17]])
def test_catalogue_references(subject, ids):
    plan = subject[-1]
    doc = hook.read_json(plan)
    doc["claims"]["old"]["prompts"] = ids
    plan.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="catalogue"):
        enroll(subject)


def test_targeted_pass_missing_input_drift_and_changed_contract(subject):
    root, state, _, plan = subject
    enroll(subject)
    receipt = hook.inspect_edit(state, event(subject), replay=True, only="old")
    assert receipt["results"]["old"]["status"] == "PASS"
    assert receipt["task"]["status"] == "UNKNOWN" and hook.replay_status(receipt) == 2
    labels = root / "labels"
    for text in ["unavailable", "drift", None]:
        labels.unlink() if text is None else labels.write_text(text)
        assert hook.replay_status(hook.inspect_edit(state, event(subject))) == 2
    labels.write_text("old new")
    assert hook.replay_status(hook.inspect_edit(state, event(subject))) == 0
    plan.write_text("{}")
    assert hook.inspect_edit(state, event(subject))["status"] == "UNKNOWN"


def test_original_repaired_withdrawn_restored(subject):
    root, state, _, _ = subject
    enroll(subject)
    config = hook.read_json(state / "adoption.json")
    for value, code in [("old", 1), ("old new", 0), ("old", 1), ("old new", 0)]:
        (root / "labels").write_text(value)
        result = hook.inspect_edit(state, event(subject, "Replay"), replay=True)
        assert hook.replay_status(result) == code
    rows = assurance_history.read_session(state, "trial")
    assert task.withdrawal(config, rows)["status"] == "WITHDRAWAL_REPRODUCED"
    for bad in [rows[:3], rows[::-1], [rows[0], rows[1], rows[1], rows[3]]]:
        with pytest.raises(ValueError):
            task.withdrawal(config, bad)
    (root / "labels").write_text("new old")
    run = subprocess.run([sys.executable, "-I", "-m", "mathgraph_check.codex_hook",
                          "withdrawal", "--session", "trial", "--state", str(state)],
                         capture_output=True, text=True)
    assert run.returncode == 2 and "stale" in run.stdout


@pytest.mark.parametrize("defer", ["0", "1"])
def test_packaged_post_tool(subject, defer):
    root, state, checker, plan = subject
    engine = [sys.executable, "-I", "-m", "mathgraph_check.codex_hook"]
    subprocess.run(engine + ["adopt", "--root", str(root), "--state", str(state),
                   "--checker", str(checker), "--task", str(plan)], check=True)
    plugin = Path(__file__).resolve().parents[1] / "plugins/devin/hooks.json"
    command = hook.read_json(plugin)["PostToolUse"][0]["hooks"][0]["command"]
    env = dict(os.environ, MATHGRAPH_DEVIN_DEFER=defer, MATHGRAPH_DEVIN_STATE=str(state),
               MATHGRAPH_DEVIN_PYTHON=sys.executable)
    def fire():
        raw = subprocess.check_output(["sh", "-c", command], cwd=root,
                                      input=json.dumps(event(subject)), text=True, env=env)
        return json.loads(raw).get("hookSpecificOutput", {}).get("additionalContext", "")
    for value, message in [("old", "Include new label"), ("new", "Restore old label"),
                           ("old new", "READY_FOR_REVIEW"), ("old", "Include new label")]:
        (root / "labels").write_text(value)
        response = fire()
        if defer == "1":
            assert "PENDING" in response
            deadline = time.monotonic() + 15
            while "PENDING" in response and time.monotonic() < deadline:
                time.sleep(.1)
                response = fire()
        assert message in response
        assert not fire()
    assert len(assurance_history.read_session(state, "trial")) == 4


def test_plan_never_adopts_or_executes(subject):
    root, state, _, plan = subject
    (root / "issue.md").write_text("Support both labels.\n")
    report = task.plan(root, ["issue.md"], "example", "0" * 40, plan)
    assert report["counts"]["documentation_candidates"] == 1
    assert report["counts"]["accepted_new_claims"] == 0
    assert len(report["questions"]) == 104
    assert report["questions"][27]["linked_claims"] == ["new"]
    assert report["questions"][103]["status"] == "UNASSESSED"
    assert not state.exists()
