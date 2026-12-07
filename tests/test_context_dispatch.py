import json

import pytest

from mathgraph_check import context_dispatch as entry


def request():
    return {"schema": "mathgraph.context-live-request.v1", "pr": 322, "head": "a" * 40, "request_id": "acceptance-1"}


@pytest.mark.parametrize("change", ["schema", "pr", "head", "request_id", "extra"])
def test_invalid_requests_cannot_dispatch(change):
    value = request()
    value[change] = False if change == "pr" else "unsupported value"
    with pytest.raises(ValueError):
        entry.plan(json.dumps(value))


def test_exact_request_uses_only_the_existing_main_workflow(monkeypatch):
    seen = []
    monkeypatch.setattr(entry, "resolve_subject", lambda pr, head: {"revision": "b" * 40})
    monkeypatch.setattr(entry.subprocess, "run", lambda command, **kwargs: seen.append((command, kwargs)))
    result = entry.dispatch(json.dumps(request()))
    command, options = seen[0]
    assert command == ["gh", "workflow", "run", "check-context-distinction.yml", "--repo", "metalogiclabs/mathgraph", "--ref", "main", "--json"]
    inputs = json.loads(options['input'])
    assert inputs == {"publish": "true", "pr": "322", "head": "a" * 40}
    assert all(type(value) is str for value in inputs.values())
    assert result['dispatch'] == 'ACCEPTED_BY_GITHUB_CLI'


def test_moved_or_undeclared_subject_cannot_dispatch(monkeypatch):
    def reject(*args):
        raise ValueError('PR changed')
    monkeypatch.setattr(entry, 'resolve_subject', reject)
    monkeypatch.setattr(entry.subprocess, 'run', lambda *a, **k: pytest.fail('must not dispatch'))
    with pytest.raises(ValueError, match='changed'):
        entry.dispatch(json.dumps(request()))
