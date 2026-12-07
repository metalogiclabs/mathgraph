import json
from dataclasses import replace

from mathgraph.certificates import TerminalForm
from mathgraph.evidence_manifest import EvidenceManifest
from mathgraph.finite_magma_world import check_finite_countermodel, constant_table
from mathgraph.hashing import sha256_hex
from mathgraph.invariants import TrustBoundaryEvidence
from mathgraph.lawbook_acceptance import lawbook_entry_from_evidence_manifest, validate_lawbook_acceptance
from mathgraph.semantic_validation import (
    SemanticValidationStatus, FormalClaim, InformalClaim, SemanticValidationEvidence,
    SemanticValidationReceipt, attach_semantic_validation_to_manifest,
    semantic_subject_hash, validate_claim_translation,
)


def _manifest(tmp_path, *, status=SemanticValidationStatus.MISSING, claims_solution=True):
    result = check_finite_countermodel("(x * y) = (y * x)", "(x * y) = x", constant_table(2, 0))
    artifact = {"claim_id": "formal", "countermodel": result.to_dict()}
    artifact_hash = sha256_hex(artifact)
    (tmp_path / "artifact.json").write_text(json.dumps(artifact, sort_keys=True), encoding="utf-8")
    manifest = EvidenceManifest(
        claim_id="formal",
        terminal_form=TerminalForm.FINITE_COUNTERMODEL,
        evidence_type="finite",
        verifier_boundary="finite_model_checker",
        artifact_hashes=(artifact_hash,),
        artifact_paths=("artifact.json",),
        claim_data={"source_equation": "(x * y) = (y * x)", "target_equation": "(x * y) = x", "table": [[0, 0], [0, 0]]},
        witness=result.witness_env,
        provenance=("p",),
        replay_instructions=("run",),
        informal_claim_id="informal",
        formal_claim_id="formal",
        semantic_validation_status=status,
        semantic_validation_evidence_refs=("ev",) if status == SemanticValidationStatus.VALIDATED else (),
    )
    path = tmp_path / "manifest.json"
    path.write_text(manifest.to_json(), encoding="utf-8")
    evidence = TrustBoundaryEvidence(
        replayable=True,
        advisory=False,
        artifact_hashes=(artifact_hash,),
        witness_checked=True,
        source_satisfied=True,
        target_violated=True,
        provenance=("p",),
        trust_level=100,
    )
    entry = lawbook_entry_from_evidence_manifest(
        manifest,
        evidence=evidence,
        metadata={"informal_claim_id": "informal", "claims_informal_solution": claims_solution},
    )
    return entry, manifest, path, evidence


def test_informal_missing_validation_cannot_claim_solution(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path, status=SemanticValidationStatus.MISSING)
    result = validate_lawbook_acceptance(entry, manifest=manifest, evidence=evidence, manifest_path=str(path))
    assert not result.ok
    assert any(v.code == "informal_solution_without_validation" for v in result.violations)


def test_semantic_rejected_blocks_informal_solution_claim(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path, status=SemanticValidationStatus.REJECTED)
    result = validate_lawbook_acceptance(entry, manifest=manifest, evidence=evidence, manifest_path=str(path))
    assert not result.ok
    assert any(v.code == "semantic_validation_rejected" for v in result.violations)


def test_semantic_status_label_does_not_validate_informal_solution(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path, status=SemanticValidationStatus.VALIDATED)
    result = validate_lawbook_acceptance(entry, manifest=manifest, evidence=evidence, manifest_path=str(path))
    assert not result.ok
    assert any(v.code == "informal_solution_without_validation" for v in result.violations)


def test_formal_only_admission_does_not_promote_optional_semantic_label(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path, status=SemanticValidationStatus.VALIDATED, claims_solution=False)
    result = validate_lawbook_acceptance(entry, manifest=manifest, evidence=evidence, manifest_path=str(path))
    assert result.ok
    assert "semantic_validation_validated" not in result.reason_codes
    assert result.metadata["semantic_validation"]["status"] != "VALIDATED"


def test_formal_only_entry_with_missing_semantic_validation_passes(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path, status=SemanticValidationStatus.MISSING, claims_solution=False)
    entry.metadata["informal_claim_id"] = ""
    result = validate_lawbook_acceptance(entry, manifest=manifest, evidence=evidence, manifest_path=str(path))
    assert result.ok


def test_lawbook_replays_bound_comparison_and_rejects_tampering(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path)
    informal = InformalClaim("informal", "The declared finite countermodel exists.")
    formal = FormalClaim("formal", "The declared finite countermodel exists.")
    ev = SemanticValidationEvidence("finite-comparison", "examples_or_test_cases")

    def verifier(i, f, ev, assumptions):
        checked = check_finite_countermodel("(x * y) = (y * x)", "(x * y) = x", constant_table(2, 0))
        result = "SUPPORTED" if i == informal.to_dict() and f == formal.to_dict() and checked.terminal_candidate_ok else "UNSUPPORTED"
        return SemanticValidationReceipt(ev.evidence_id, sha256_hex(ev.to_dict()), semantic_subject_hash(i, f, assumptions),
            "fixture-adapter", "explicit_fixture_mapping", "exact fixture only", manifest.artifact_hashes[0],
            "b" * 64, result, (manifest.artifact_hashes[0],))

    report = validate_claim_translation(informal, formal, evidence=(ev,), verifier=verifier)
    bound = attach_semantic_validation_to_manifest(manifest, report)
    path.write_text(bound.to_json())
    assert not validate_lawbook_acceptance(entry, manifest=bound, evidence=evidence, manifest_path=str(path)).ok
    assert validate_lawbook_acceptance(entry, manifest=bound, evidence=evidence, manifest_path=str(path), semantic_verifier=verifier).ok
    altered = replace(bound, validation_report_hash="0" * 64)
    assert not validate_lawbook_acceptance(entry, manifest=altered, evidence=evidence, require_replay=False, semantic_verifier=verifier).ok
    altered = replace(bound, claim_id="another-formal")
    assert not validate_lawbook_acceptance(entry, manifest=altered, evidence=evidence, require_replay=False, semantic_verifier=verifier).ok


def test_comparison_of_an_unrelated_artifact_cannot_enter_lawbook(tmp_path):
    entry, manifest, path, evidence = _manifest(tmp_path)
    i, f = InformalClaim("informal", "text"), FormalClaim("formal", "statement")
    def unrelated(i, f, ev, assumptions):
        return SemanticValidationReceipt(ev.evidence_id, sha256_hex(ev.to_dict()), semantic_subject_hash(i, f, assumptions),
            "fixture-adapter", "unit comparison", "unrelated artifact", "a" * 64, "b" * 64, "SUPPORTED", ("unrelated",))
    report = validate_claim_translation(i, f, evidence=(SemanticValidationEvidence("other", "theorem_statement_match"),), verifier=unrelated)
    bound = attach_semantic_validation_to_manifest(manifest, report)
    path.write_text(bound.to_json())
    assert not validate_lawbook_acceptance(entry, manifest=bound, evidence=evidence, manifest_path=str(path), semantic_verifier=unrelated).ok
