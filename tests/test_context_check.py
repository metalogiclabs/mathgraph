import copy
import base64
import json
import subprocess
import sys

import pytest

from mathgraph_check import context_check as check
from mathgraph_check import publish_context_check as app

REVISION = "a" * 40


def collected(ids=("choice",)):
    rows = []
    for cid in ids:
        rows.append({"id": cid, "fresh": {c: [{"returned": c}] * 2 for c in "AB"},
                     "sequences": {order: {"observed": [{"returned": c} for c in order], "cache_hits": 1}
                                   for order in check.SEQUENCES}})
    return {"schema": check.SCHEMA, "revision": REVISION, "repository": "cantools/cantools", "dimensions": rows}


def raw(data):
    return json.dumps(data, allow_nan=False).encode()


def test_finite_context_equivalence_retains_unknown_owner_review():
    report = check.evaluate(raw(collected()), REVISION)
    assert report["status"] == "PASS"
    assert report["claims"]["choice"]["passed"] == 12
    assert report["evidence_profile"]["pending_review"] == ["choice"]
    assert report["evidence_profile"]["recorded_confirmed_inventory"]["total"] == 0


def test_mixed_context_alias_is_distinct_from_generic_corruption_or_control_failure():
    data = collected()
    data["dimensions"][0]["sequences"]["ABA"]["observed"][1] = {"returned": "A"}
    row = check.evaluate(raw(data), REVISION)["claims"]["choice"]
    assert row["status"] == "FAIL"
    assert row["alias_cases"] == ["ABA-1"]
    assert row["pattern"] == "CONTEXT_ALIASING_CANDIDATE"
    data["dimensions"][0]["sequences"]["ABA"]["observed"][1] = {"returned": "unrelated"}
    assert check.evaluate(raw(data), REVISION)["claims"]["choice"]["pattern"] == "CONTEXT_MISMATCH"
    data["dimensions"][0]["sequences"]["AAA"]["observed"][0] = {"raised": "TypeError"}
    assert check.evaluate(raw(data), REVISION)["claims"]["choice"]["pattern"] == "CONTROL_FAILURE"


@pytest.mark.parametrize("mutation", ["missing-call", "missing-control", "unstable", "nondistinct", "missing-activity", "unrecorded-result"])
def test_incomplete_or_uninformative_measurements_stay_unknown(mutation):
    data = collected()
    row = data["dimensions"][0]
    if mutation == "missing-call":
        row["sequences"]["ABA"]["observed"].pop()
    elif mutation == "missing-control":
        del row["sequences"]["AAA"]
    elif mutation == "unstable":
        row["fresh"]["A"][1] = {"returned": "other"}
    elif mutation == "nondistinct":
        row["fresh"]["B"] = row["fresh"]["A"]
    elif mutation == "missing-activity":
        del row["sequences"]["ABA"]["cache_hits"]
    else:
        row["sequences"]["ABA"]["observed"][0] = {}
    assert check.evaluate(raw(data), REVISION)["status"] == "UNKNOWN"


def test_cache_bypass_cannot_hide_all_disabled_caching_or_observed_failures():
    data = collected(("cacheable", "callback"))
    for sequence in data["dimensions"][1]["sequences"].values():
        sequence["cache_hits"] = 0
    assert check.evaluate(raw(data), REVISION)["status"] == "PASS"
    for sequence in data["dimensions"][0]["sequences"].values():
        sequence["cache_hits"] = 0
    assert check.evaluate(raw(data), REVISION)["status"] == "UNKNOWN"
    data["dimensions"][1]["sequences"]["AAA"]["observed"][0] = {"raised": "AttributeError"}
    assert check.evaluate(raw(data), REVISION)["status"] == "FAIL"


def test_bad_inventory_or_revision_is_rejected():
    data = collected()
    with pytest.raises(ValueError, match="revision"):
        check.evaluate(raw(data), "b" * 40)
    data["dimensions"].append(copy.deepcopy(data["dimensions"][0]))
    with pytest.raises(ValueError, match="unique"):
        check.evaluate(raw(data), REVISION)


@pytest.mark.parametrize("data", [[], None, {"schema": check.SCHEMA, "revision": REVISION, "dimensions": [None]}])
def test_malformed_top_level_records_are_rejected(data):
    with pytest.raises(ValueError):
        check.evaluate(raw(data), REVISION)


def saved(tmp_path, *, failure=False):
    data = collected(sorted(app.DIMENSIONS))
    if failure:
        data["dimensions"][0]["sequences"]["ABA"]["observed"][1] = {"returned": "A"}
    path = tmp_path / "report"
    check.write_report(raw(data), REVISION, path)
    return path


def test_app_payload_rebuilds_status_and_never_promotes_pending_review(tmp_path):
    path = saved(tmp_path)
    assert app.payload(path, REVISION, "c" * 40, "https://example.org/run")["conclusion"] == "neutral"
    reported = json.loads((path / "report.json").read_text())
    reported["status"] = "FAIL"
    (path / "report.json").write_text(json.dumps(reported))
    with pytest.raises(ValueError, match="rebuilt"):
        app.validate(path, REVISION)


@pytest.mark.parametrize("mutation", ["drop-dimension", "casebook", "wrong-repository", "wrong-revision"])
def test_app_cannot_publish_incomplete_or_changed_evidence(tmp_path, mutation):
    path = saved(tmp_path)
    if mutation == "casebook":
        (path / "casebook.json").write_text('{}')
    elif mutation == "wrong-revision":
        with pytest.raises(ValueError):
            app.validate(path, "f" * 40)
        return
    else:
        data = json.loads((path / "observations.json").read_text())
        if mutation == "drop-dimension":
            data["dimensions"].pop()
        else:
            data["repository"] = "other/subject"
        (path / "observations.json").write_text(json.dumps(data))
    with pytest.raises(ValueError):
        app.validate(path, REVISION)


def test_cli_app_transport_and_readback_share_the_counterexample(tmp_path, monkeypatch):
    data = collected(sorted(app.DIMENSIONS))
    data["dimensions"][0]["sequences"]["ABA"]["observed"][1] = {"returned": "A"}
    input_path, out = tmp_path / "raw.json", tmp_path / "report"
    input_path.write_bytes(raw(data))
    run = subprocess.run([sys.executable, "-m", "mathgraph_check.codex_hook", "check-context",
                          "--observations", str(input_path), "--revision", REVISION,
                          "--out", str(out)], capture_output=True, text=True)
    assert run.returncode == 1, run.stderr
    assert json.loads(run.stdout)["status"] == "FAIL"
    assert "CONTEXT_ALIASING_CANDIDATE" in (out / "report.html").read_text()
    posted = []
    pr = {"state": "open", "head": {"sha": "c" * 40, "repo": {"full_name": "metalogiclabs/mathgraph"}},
          "base": {"repo": {"full_name": "metalogiclabs/mathgraph"}}}
    def api(endpoint, **kwargs):
        if kwargs.get("method") == "POST":
            posted.append(kwargs["body"])
            return {"id": 123}
        return pr
    monkeypatch.setattr(app, "api", api)
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    def readback(endpoint):
        return {**posted[-1], "output": {**posted[-1]["output"], "annotations_count": 0},
                "app": {"id": app.APP_ID}, "html_url": "https://example.org/check"}
    monkeypatch.setattr(app, "readback_check", readback)
    assert app.publish(out, REVISION, 1, "c" * 40) == "https://example.org/check"
    assert posted[0]["conclusion"] == "failure"
    assert 'ABA-1' in posted[0]["output"]["summary"]
    pr["head"]["sha"] = "d" * 40
    with pytest.raises(ValueError, match="changed"):
        app.publish(out, REVISION, 1, "c" * 40)
    assert len(posted) == 1


@pytest.mark.parametrize("declaration", ["matching", "wrong-revision", "missing", "wrong-app"])
def test_live_publication_binds_external_declaration_and_retains_readback(tmp_path, monkeypatch, declaration):
    path = saved(tmp_path, failure=True)
    pr = {"state": "open", "head": {"sha": "c" * 40, "repo": {"full_name": "metalogiclabs/mathgraph"}},
          "base": {"repo": {"full_name": "metalogiclabs/mathgraph"}}}
    subject = {"schema": "mathgraph.context-subject.v1", "repository": "cantools/cantools",
               "revision": "d" * 40 if declaration == "wrong-revision" else REVISION}
    posted = []
    def api(endpoint, **kwargs):
        if '/contents/' in endpoint:
            if declaration == "missing":
                return {}
            return {"encoding": "base64", "content": base64.b64encode(json.dumps(subject).encode()).decode()}
        if kwargs.get("method") == "POST":
            posted.append(kwargs["body"])
            return {"id": 123}
        return pr
    def readback(endpoint):
        return {**posted[-1], "id": 123, "app": {"id": 0 if declaration == "wrong-app" else app.APP_ID},
                "html_url": "https://example.org/live-check"}
    monkeypatch.setattr(app, "api", api)
    monkeypatch.setattr(app, "readback_check", readback)
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    receipt = tmp_path / 'publication.json'
    if declaration == "matching":
        assert app.publish(path, REVISION, 1, "c" * 40, require_declaration=True, receipt=receipt) == "https://example.org/live-check"
        recorded = json.loads(receipt.read_text())
        assert recorded['app_id'] == app.APP_ID
        assert recorded['conclusion'] == 'failure'
        assert recorded['subject_declaration_checked'] is True
        assert recorded['subject_revision'] == REVISION
        assert 'ABA-1' in recorded['summary']
    elif declaration == "wrong-app":
        with pytest.raises(RuntimeError, match='identity'):
            app.publish(path, REVISION, 1, "c" * 40, require_declaration=True, receipt=receipt)
        assert not receipt.exists()
    else:
        with pytest.raises(ValueError, match='declare'):
            app.publish(path, REVISION, 1, "c" * 40, require_declaration=True, receipt=receipt)
        assert not posted


@pytest.mark.parametrize("change", ["schema", "repository", "revision", "extra-field", "not-an-object"])
def test_live_subject_resolution_rejects_unsupported_declarations(monkeypatch, change):
    pr = {"state": "open", "head": {"sha": "c" * 40, "repo": {"full_name": "metalogiclabs/mathgraph"}},
          "base": {"repo": {"full_name": "metalogiclabs/mathgraph"}}}
    subject = {"schema": "mathgraph.context-subject.v1", "repository": "cantools/cantools", "revision": REVISION}
    if change == "not-an-object":
        subject = []
    elif change == "extra-field":
        subject['command'] = 'unrecognized observer'
    else:
        subject[change] = 'unsupported'
    def api(endpoint, **kwargs):
        if '/contents/' in endpoint:
            return {"encoding": "base64", "content": base64.b64encode(json.dumps(subject).encode()).decode()}
        return pr
    monkeypatch.setattr(app, "api", api)
    with pytest.raises(ValueError, match='declare'):
        app.resolve_subject(1, 'c' * 40)


@pytest.mark.parametrize('repository', ['cantools/cantools', 'metalogiclabs/cantools'])
def test_publication_binds_source_repository(tmp_path, repository):
    data = collected(sorted(app.DIMENSIONS))
    data['repository'] = repository
    out = tmp_path / 'subject'
    check.write_report(json.dumps(data).encode(), REVISION, out)
    result = app.payload(out, REVISION, 'c' * 40, 'https://example.org/run', repository)
    assert repository in result['output']['summary']
    other = 'metalogiclabs/cantools' if repository == 'cantools/cantools' else 'cantools/cantools'
    with pytest.raises(ValueError, match='subject'):
        app.payload(out, REVISION, 'c' * 40, 'https://example.org/run', other)
