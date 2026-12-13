import json

import pytest

from mathgraph_check import discovery


def spec(**fields):
    return dict(version=2, claim="public", consumer="reader after serialization",
                pairs={"a": [1, 2], "b": [2, {"via": "copy"}]}) | fields


def load(**fields):
    plan, inputs = discovery.load(json.dumps(spec(**fields)), {"public": "basic"})
    return dict(plan, inputs=inputs)


@pytest.mark.parametrize("bad", [
    {"version": 2.0}, {"claim": "other"}, {"consumer": "  "}, {"pairs": {}},
    {"pairs": {"same": [1, 1]}}, {"pairs": {"one": [1]}},
    {"pairs": {"a": [1, 2], "b": [2, 1]}}, {"expected": True},
    {"pairs": {"big": ["a" * 513, 2]}},
    {"pairs": {str(i): [0, i+1] for i in range(1024)}},
])
def test_invalid_comparisons(bad):
    with pytest.raises(ValueError):
        load(**bad)


def test_consumer_comparisons_reuse_results_and_prioritize_new_splits(monkeypatch):
    plan = load()
    def batch(root, checker, claim, inputs, timeout):
        assert list(inputs.values()) == [1, 2, {"via": "copy"}]
        return {"0": True, "1": 1, "2": 1}
    monkeypatch.setattr(discovery.casebook, "measure", batch)
    plan["before"] = discovery.measure(None, None, plan, 5)
    now = dict(plan["before"])
    initial = discovery.analyze(plan, now)
    assert initial["comparison"] == "a" and initial["new_disagreements"] == 0
    now['{"via": "copy"}'] = 0
    new = discovery.analyze(plan, now)
    assert new["comparison"] == "b" and new["previous"] == [1, 1]
    assert new["observed"] == [1, 0] and new["disagreements"] == 2
    assert new["new_disagreements"] == 1
    # Shared wrong answers cannot be diagnosed by equality.
    assert discovery.analyze(plan, dict.fromkeys(now, 0))["status"] == "NO_DISTINCTION_FOUND"


def test_advisory_does_not_rewrite_claim_or_mask_missing_evidence(tmp_path):
    from mathgraph_check import codex_hook as hook

    root = tmp_path / "subject"
    root.mkdir()
    manifest = root / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(json.dumps(dict(version=1, claims={"public": "Smoke"},
        routes=[dict(conclusion="public", inputs=["data"])])))
    data = root / "data"
    data.write_text("green")
    checker = tmp_path / "checker"
    checker.write_text("""#!/usr/bin/env python3
import json, sys
from pathlib import Path
if len(sys.argv) == 2:
    print(json.dumps(dict(expected=True, observed=Path("data").is_file())))
else:
    value = Path("data").read_text()
    observed = {k: "green" if x == 1 else value for k,x in json.load(sys.stdin)["inputs"].items()}
    print(json.dumps(dict(observed={} if value == "missing" else observed)))
""")
    checker.chmod(0o700)
    plan = tmp_path / "plan"
    plan.write_text(json.dumps(spec(pairs={"read": [1, 2]})))
    state = tmp_path / "state"
    hook.adopt(root, state, checker, 10, discover=plan)
    event = dict(session_id="compare", cwd=str(root), hook_event_name="PostToolUse", tool_name="edit")
    data.write_text("red")
    receipt = hook.inspect_edit(state, event)
    assert receipt["discovery"]["new_disagreements"] == 1
    assert "Advisory only" in str(hook.contextualize(receipt))
    assert hook.replay_status(receipt) == 0
    data.write_text("missing")
    for _ in range(2):
        assert hook.inspect_edit(state, event)["discovery"]["status"] == "UNKNOWN"
    data.write_text("green")
    assert hook.inspect_edit(state, event)["discovery"]["status"] == "NO_DISTINCTION_FOUND"
    plan.write_text("{}")
    assert hook.replay_status(hook.inspect_edit(state, event)) == 2
