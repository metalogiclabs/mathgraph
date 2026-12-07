import hashlib
import json

import pytest

from mathgraph_check.claim_profile import main, profile


REVISION = "a" * 40
RAW = json.dumps({"claims": {"good": {"expectation": "Retain metadata"},
    "bad": {"expectation": "Retain stored epochs", "critical": True},
    "unassessed": {"expectation": "Retain caller units"}}}).encode()
SHA = hashlib.sha256(RAW).hexdigest()


def observation():
    return {"contract_sha256": SHA, "revision": REVISION, "claims": {
        "good": {"status": "PASS", "method": "finite native test", "reference": "receipt-1", "scope": "one stated fixture"},
        "bad": {"status": "FAIL", "method": "finite native test", "reference": "receipt-2", "scope": "one stated fixture"}}}


def review():
    return {"contract_sha256": SHA, "reviewer": "Recorded owner", "reference": "review-record-1",
            "confirmed_claims": ["good", "bad", "unassessed"]}


def test_failed_and_initially_unassessed_claims_remain_in_reviewed_denominator():
    r = profile(RAW, observation(), revision=REVISION, review=review())
    c = r["recorded_confirmed_inventory"]
    assert (c["total"], c["supported"], c["failed"], c["unknown"]) == (3, 1, 1, 1)
    assert c["support_percent"] == pytest.approx(100 / 3)
    assert c["assessment_percent"] == pytest.approx(200 / 3)
    assert r["critical_failures"] == ["bad"]


def test_proposal_and_passing_evidence_do_not_confirm_the_requirement():
    r = profile(RAW, observation(), revision=REVISION)
    assert r["recorded_confirmed_inventory"]["total"] == 0
    assert r["recorded_confirmed_inventory"]["support_percent"] is None
    assert r["pending_review"] == ["bad", "good", "unassessed"]
    assert r["failed_claims"] == ["bad"]


@pytest.mark.parametrize("field,value", [("revision", "b" * 40), ("contract_sha256", "b" * 64)])
def test_stale_revision_or_changed_contract_cannot_reuse_a_pass(field, value):
    o = observation()
    o[field] = value
    r = profile(RAW, o, revision=REVISION, review=review())
    assert r["recorded_confirmed_inventory"]["unknown"] == 3
    assert r["recorded_confirmed_inventory"]["supported"] == 0


@pytest.mark.parametrize("field", ["method", "reference", "scope"])
def test_an_unsupported_pass_label_cannot_earn_coverage(field):
    o = observation()
    del o["claims"]["good"][field]
    r = profile(RAW, o, revision=REVISION)
    assert r["claims"]["good"]["status"] == "UNKNOWN"


@pytest.mark.parametrize("mutation", ["wrong-contract", "unknown-claim", "duplicate-claim", "missing-reference"])
def test_invalid_review_does_not_change_the_denominator(mutation):
    r = review()
    if mutation == "wrong-contract": r["contract_sha256"] = "b" * 64
    if mutation == "unknown-claim": r["confirmed_claims"].append("invented")
    if mutation == "duplicate-claim": r["confirmed_claims"].append("bad")
    if mutation == "missing-reference": del r["reference"]
    with pytest.raises(ValueError): profile(RAW, observation(), revision=REVISION, review=r)


def test_empty_inventory_is_undefined_not_perfect():
    raw = b'{"claims": {}}'
    r = profile(raw, {}, revision=REVISION)
    assert r["proposed_inventory"]["total"] == 0
    assert r["proposed_inventory"]["support_percent"] is None


def test_duplicate_claim_identifiers_are_rejected():
    with pytest.raises(ValueError):
        profile(b'{"claims":{"a":{},"a":{}}}', {}, revision=REVISION)


@pytest.mark.parametrize("raw", [b'[]', b'null'])
def test_nonobject_inventory_is_rejected(raw):
    with pytest.raises(ValueError): profile(raw, {}, revision=REVISION)


def test_nonobject_review_is_rejected():
    with pytest.raises(ValueError): profile(RAW, observation(), revision=REVISION, review=[])


def test_cli_retains_existing_report(tmp_path):
    c, o, out = (tmp_path / name for name in ("contract.json", "observation.json", "report.json"))
    c.write_bytes(RAW)
    o.write_text(json.dumps(observation()))
    args = ["--contract", str(c), "--observation", str(o), "--revision", REVISION, "--out", str(out)]
    assert main(args) == 0
    first = out.read_bytes()
    assert main(args) == 2
    assert out.read_bytes() == first
