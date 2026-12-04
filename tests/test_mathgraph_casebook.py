import json
import subprocess
import sys

import pytest
from mathgraph_check import casebook
from mathgraph_check import codex_hook as hook


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    state = tmp_path / "state"
    data = root / "sequence.json"
    data.write_text(json.dumps(["a", "b", "c", "d"]))
    declaration = root / hook.MANIFEST
    declaration.parent.mkdir()
    declaration.write_text(
        json.dumps(
            {
                "version": 1,
                "claims": {"position": "Public positions are one-based"},
                "routes": [{"conclusion": "position", "inputs": ["sequence.json"]}],
            }
        )
    )
    book = root / "cases.json"
    book.write_text(
        json.dumps(
            {
                "version": 1,
                "claims": {
                    "position": {
                        str(i): {"input": i, "expected": v}
                        for i, v in enumerate(["a", "b", "c", "d"], 1)
                    }
                },
            }
        )
    )
    checker = tmp_path / "witness"
    checker.write_text(
        "#!"
        + sys.executable
        + """
import json, pathlib, sys
values = json.loads(pathlib.Path("sequence.json").read_text())
if sys.argv[2:] == ["--observe-cases"]:
    payload = json.load(sys.stdin)
    assert set(payload) == {"inputs"}
    print(json.dumps({"observed": {k: values[v-1] for k, v in payload["inputs"].items()}}))
else:
    print(json.dumps({"expected": ["a","b","c"], "observed": values[:3]}))
    sys.exit(int(values[:3] != ["a","b","c"]))
"""
    )
    checker.chmod(0o755)
    hook.adopt(root, state, checker, 3, casebook=book)
    return root, state, checker, book, data


def test_counterexample_survives_hook_gate_repair_and_history(project):
    root, state, _checker, _book, data = project
    event = {"cwd": str(root), "session_id": "editor", "hook_event_name": "PostToolUse"}
    data.write_text(json.dumps(["a", "b", "c", "c"]))
    receipt = hook.inspect_edit(state, event)
    row = receipt["results"]["position"]
    assert hook.replay_status(receipt) == 1
    assert (row["status"], row["checker_status"]) == ("FAIL", "PASS")
    assert row["casebook"] == {
        "total": 4,
        "passed": 3,
        "status": "FAIL",
        "failures": {"4": {"input": 4, "expected": "d", "observed": "c"}},
    }
    summary = hook.contextualize(receipt)["hookSpecificOutput"][
        "additionalContext"
    ].split("Recorded observations")[0]
    assert 'case "4" (1/4 failed): expected "d", observed "c", input 4' in summary
    assert hook.inspect_edit(state, event) is None
    data.write_text(json.dumps(["a", "b", "c", "d"]))
    repair = hook.inspect_edit(state, event)
    assert hook.replay_status(repair) == 0
    assert repair["results"]["position"]["casebook"]["passed"] == 4
    entries = hook.history.read_session(state, "editor")
    assert [entry["receipt"]["results"]["position"]["status"] for entry in entries] == [
        "FAIL",
        "PASS",
    ]


def test_changed_or_removed_casebook_requires_review_and_failed_adoption_is_atomic(
    project,
):
    root, state, checker, book, data = project
    original = book.read_bytes()
    identity = (state / "adoption.json").read_bytes()
    event = hook.event_for_command(state, "editor", "Replay")
    book.write_bytes(original + b" ")
    assert hook.trace(state)["status"] == "UNKNOWN"
    assert hook.inspect_edit(state, event, replay=True)["status"] == "UNKNOWN"
    book.unlink()
    assert hook.inspect_edit(state, event, replay=True)["status"] == "UNKNOWN"
    book.write_bytes(original)
    data.write_text(json.dumps(["a", "b", "c", "wrong"]))
    with pytest.raises(ValueError, match="baseline did not pass"):
        hook.adopt(root, state, checker, 3, casebook=book)
    assert (state / "adoption.json").read_bytes() == identity
    assert hook.replay_status(hook.inspect_edit(state, event, replay=True)) == 1


@pytest.mark.parametrize(
    "result",
    [
        ("{}", 0),
        ('{"observed":{}}', 0),
        ('{"observed":{"a":2,"extra":2}}', 0),
        ('{"observed":{"a":2,"a":1}}', 0),
        ('{"observed":{"a":NaN}}', 0),
        ('{"observed":{"a":1}}', 1),
        ("", 2),
    ],
)
def test_incomplete_or_ambiguous_observations_are_unknown(
    monkeypatch, tmp_path, result
):
    output, code = result
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess([], code, output, "error"),
    )
    cases = {"a": {"input": 7, "expected": 1}}
    assert (
        casebook.observe(tmp_path, tmp_path / "witness", "position", cases, 1)["status"]
        == "UNKNOWN"
    )


def test_expected_and_observed_have_distinct_json_types_and_ids_can_reorder(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(
            [], 0, '{"observed":{"b":0,"a":true}}', ""
        ),
    )
    cases = {"a": {"input": 7, "expected": 1}, "b": {"input": 8, "expected": 0}}
    evidence = casebook.observe(tmp_path, tmp_path / "witness", "position", cases, 1)
    assert evidence["passed"] == 1 and list(evidence["failures"]) == ["a"]


def test_concurrent_casebook_change_cannot_return_green(project, monkeypatch):
    _root, state, _checker, book, _data = project
    observe = casebook.observe

    def changing(*args):
        result = observe(*args)
        book.write_bytes(book.read_bytes() + b" ")
        return result

    monkeypatch.setattr(casebook, "observe", changing)
    receipt = hook.inspect_edit(
        state, hook.event_for_command(state, "editor", "Replay"), replay=True
    )
    assert receipt["status"] == "UNKNOWN"


@pytest.mark.parametrize(
    "claims",
    [
        {"another": {"x": {"input": 1, "expected": 1}}},
        {"position": {}},
        {"position": {"x": {"input": 1}}},
    ],
)
def test_invalid_casebooks_cannot_replace_adoption(project, claims):
    root, state, checker, book, _data = project
    book.write_text(json.dumps({"version": 1, "claims": claims}))
    with pytest.raises(ValueError):
        hook.adopt(root, state, checker, 3, casebook=book)


@pytest.mark.parametrize(
    "raw",
    [
        b'{"expected":"east","observed":"west","observed":"east"}',
        b'{"case":{"id":1,"id":2},"expected":1,"observed":1}',
        b'{"case":NaN,"expected":1,"observed":1}',
        b'{"expected":"\\ufffd","observed":"\xff"}',
    ],
)
def test_primary_witness_rejects_ambiguous_or_unreadable_evidence(tmp_path, raw):
    checker = tmp_path / "checker"
    checker.write_text("#!" + sys.executable + "\nimport sys\nsys.stdout.buffer.write(" + repr(raw) + ")\n")
    checker.chmod(0o755)
    assert hook.check(tmp_path, checker, "claim", 3)["status"] == "UNKNOWN"


def test_casebook_invalid_output_bytes_do_not_match_replacement_character(tmp_path):
    checker = tmp_path / "checker"
    checker.write_text("#!" + sys.executable + "\nimport sys\nsys.stdout.buffer.write(b'{\"observed\":{\"a\":\"\\xff\"}}')\n")
    checker.chmod(0o755)
    result = casebook.observe(tmp_path, checker, "claim", {"a": {"input": 1, "expected": "\ufffd"}}, 3)
    assert result["status"] == "UNKNOWN"


def test_known_failure_keeps_incomplete_casebook_pending(project):
    root, state, _checker, _book, data = project
    event = hook.event_for_command(state, "monitor", "PostToolUse")
    data.write_text('["wrong"]')
    first = hook.inspect_edit(state, event)
    row = first["results"]["position"]
    assert (row["checker_status"], row["casebook"]["status"]) == ("FAIL", "UNKNOWN")
    assert hook.replay_status(first) == 2
    repeated = hook.inspect_edit(state, event)
    assert repeated["results"] == first["results"]
    data.write_text('["wrong", "b", "c", "d"]')
    assert hook.replay_status(hook.inspect_edit(state, event)) == 1
    data.write_text('["a", "b", "c", "d"]')
    assert hook.replay_status(hook.inspect_edit(state, event)) == 0
