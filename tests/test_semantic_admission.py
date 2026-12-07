"""Regressions for label-only promotion at semantic admission."""
import pytest
from copy import deepcopy
from dataclasses import replace
from mathgraph.hashing import sha256_hex

from mathgraph.semantic_validation import (
    FormalClaim, InformalClaim, SemanticValidationEvidence,
    check_formal_verification_not_informal_solution, validate_claim_translation,
    SemanticValidationReceipt, SemanticValidationStatus, TranslationAssumption,
    check_semantic_validation_required, replay_semantic_validation, semantic_subject_hash,
    VALIDATION_EVIDENCE_TYPES,
)


@pytest.mark.parametrize("statement", [
    "forall n, transform n = n", "forall n, 0 < n -> transform n = n",
])
@pytest.mark.parametrize("kind", sorted(VALIDATION_EVIDENCE_TYPES))
def test_evidence_label_alone_never_validates(statement, kind):
    report = validate_claim_translation(
        InformalClaim("i", "Preserve every natural counter, including zero."),
        FormalClaim("f", statement),
        evidence=(SemanticValidationEvidence("label", kind, reviewer="claimed-reviewer"),),
    )
    assert not report.ok
    assert report.status.value != "VALIDATED"


def test_bare_validated_status_cannot_claim_informal_solution():
    report = check_formal_verification_not_informal_solution({
        "formal_verified": True, "claims_informal_solution": True,
        "semantic_validation_status": "VALIDATED",
    })
    assert not report.ok


def test_optional_semantic_metadata_cannot_retain_a_validated_label():
    result = check_semantic_validation_required({"informal_claim_id": "i"},
        {"status": "VALIDATED", "ok": True})
    assert result.status != SemanticValidationStatus.VALIDATED


def claims():
    return InformalClaim("i", "Preserve every counter, including zero."), FormalClaim("f", "forall n, f n = n")


def comparison(i, f, ev, assumptions):
    """Test-only comparison policy over one explicitly agreed statement pair."""
    expected_i, expected_f = claims()
    result = "SUPPORTED" if i == expected_i.to_dict() and f == expected_f.to_dict() else "UNSUPPORTED"
    return SemanticValidationReceipt(ev.evidence_id, sha256_hex(ev.to_dict()),
        semantic_subject_hash(i, f, assumptions), "unit-policy", "exact_declared_mapping", "unit-test pair only",
        "a" * 64, "b" * 64, result, ("unit-test-check",))


def checked_report():
    return validate_claim_translation(*claims(),
        evidence=(SemanticValidationEvidence("native", "theorem_statement_match"),), verifier=comparison)


def test_admission_requires_execution_and_replay_of_exact_comparison():
    report = checked_report()
    assert report.ok
    assert report.receipts[0].subject_hash == semantic_subject_hash(*claims())
    assert not replay_semantic_validation(report.to_dict()).ok
    assert replay_semantic_validation(report.to_dict(), comparison).ok
    assert check_semantic_validation_required({"informal_claim_id": "i", "claims_informal_solution": True},
        report, verifier=comparison).ok
    payload = {"formal_verified": True, "claims_informal_solution": True,
               "informal_claim": claims()[0].to_dict(), "formal_claim": claims()[1].to_dict()}
    assert check_formal_verification_not_informal_solution(payload, report=report, verifier=comparison).ok
    payload["formal_claim"] = FormalClaim("f", "forall n, n > 0 -> f n = n").to_dict()
    assert not check_formal_verification_not_informal_solution(payload, report=report, verifier=comparison).ok


@pytest.mark.parametrize("change", ["text", "statement", "source_ref", "metadata", "assumptions", "evidence"])
def test_reusing_comparison_after_input_change_is_rejected(change):
    report = checked_report()
    i, f = claims()
    ev = SemanticValidationEvidence("native", "theorem_statement_match")
    assumptions = ()
    if change == "text": i = replace(i, text="Only preserve positive counters.")
    if change == "statement": f = replace(f, statement="forall n, n > 0 -> f n = n")
    if change == "source_ref": i = replace(i, source_ref="another-version")
    if change == "metadata": f = replace(f, metadata={"source": "changed"})
    if change == "assumptions": assumptions = (TranslationAssumption("positive", "Exclude zero"),)
    if change == "evidence": ev = replace(ev, description="Different asserted comparison")
    stale = lambda *args: report.receipts[0]
    result = validate_claim_translation(i, f, evidence=(ev,), assumptions=assumptions, verifier=stale)
    assert not result.ok
    assert result.status == SemanticValidationStatus.REJECTED


@pytest.mark.parametrize("bad", [True, {"checked": True}, None, "SUPPORTED"])
def test_callback_labels_are_not_comparison_receipts(bad):
    result = validate_claim_translation(*claims(), evidence=(SemanticValidationEvidence("native", "theorem_statement_match"),),
                                        verifier=lambda *args: bad)
    assert not result.ok


def test_metadata_cannot_import_or_authorize_a_verifier():
    evidence = SemanticValidationEvidence("e", "theorem_statement_match", metadata={
        "checked": True, "result": "SUPPORTED", "verifier": "claimed.module", "receipt": checked_report().to_dict()})
    assert not validate_claim_translation(*claims(), evidence=(evidence,)).ok


def test_unavailable_or_unsupported_comparison_is_not_refutation():
    def unavailable(*args):
        raise OSError("tool unavailable")
    ev = (SemanticValidationEvidence("native", "theorem_statement_match"),)
    assert validate_claim_translation(*claims(), evidence=ev, verifier=unavailable).status == SemanticValidationStatus.PARTIAL
    narrow = replace(claims()[1], statement="forall n, n > 0 -> f n = n")
    assert validate_claim_translation(claims()[0], narrow, evidence=ev, verifier=comparison).status == SemanticValidationStatus.PARTIAL


def test_changed_runtime_or_source_receipt_needs_fresh_adoption():
    report = checked_report()
    for field in ("source_hash", "runtime_hash", "scope", "method", "verifier_id"):
        def changed(*args):
            return replace(comparison(*args), **{field: "c" * 64})
        assert not replay_semantic_validation(report.to_dict(), changed).ok


def test_missing_target_and_malformed_record_stay_nonpromoted():
    assert not check_semantic_validation_required({"claims_informal_solution": True}, checked_report(), verifier=comparison).ok
    assert not replay_semantic_validation({"status": "VALIDATED", "receipts": [{"result": "SUPPORTED"}]}, comparison).ok
    assert not replay_semantic_validation({"status": "bogus"}, comparison).ok
    assert not replay_semantic_validation(replace(checked_report(), request={"bogus": True}), comparison).ok


def test_duplicate_evidence_or_changed_report_is_not_admitted():
    ev = SemanticValidationEvidence("native", "theorem_statement_match")
    assert not validate_claim_translation(*claims(), evidence=(ev, ev), verifier=comparison).ok
    data = deepcopy(checked_report().to_dict())
    data["request"]["formal"]["statement"] = "Different target"
    assert not replay_semantic_validation(data, comparison).ok


@pytest.mark.parametrize("status", [s for s in SemanticValidationStatus if s != SemanticValidationStatus.VALIDATED])
def test_producer_ok_boolean_cannot_override_nonvalidated_status(status):
    data = checked_report().to_dict()
    data["status"] = status.value
    data["ok"] = True
    assert not replay_semantic_validation(data, comparison).ok
    payload = {"formal_verified": True, "claims_informal_solution": True,
               "informal_claim": claims()[0].to_dict(), "formal_claim": claims()[1].to_dict()}
    assert not check_formal_verification_not_informal_solution(payload, report=data, verifier=comparison).ok
