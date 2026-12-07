"""Semantic validation boundary between informal claims and formal artifacts."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from copy import deepcopy
import re
from typing import Any, Callable

from mathgraph.hashing import sha256_hex


class SemanticValidationStatus(str, Enum):
    MISSING = "MISSING"
    ADVISORY_ONLY = "ADVISORY_ONLY"
    PARTIAL = "PARTIAL"
    VALIDATED = "VALIDATED"
    REJECTED = "REJECTED"


@dataclass(frozen=True)
class InformalClaim:
    claim_id: str
    text: str
    source_ref: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"claim_id": self.claim_id, "text": self.text, "source_ref": self.source_ref, "metadata": dict(self.metadata)}


@dataclass(frozen=True)
class FormalClaim:
    claim_id: str
    statement: str
    formal_system: str = "mathgraph.finite_magma_world"
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"claim_id": self.claim_id, "statement": self.statement, "formal_system": self.formal_system, "metadata": dict(self.metadata)}


@dataclass(frozen=True)
class TranslationAssumption:
    assumption_id: str
    description: str
    status: str = "ASSUMED"

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass(frozen=True)
class SemanticValidationEvidence:
    evidence_id: str
    evidence_type: str
    description: str = ""
    reviewer: str = ""
    model_generated: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "evidence_type": self.evidence_type,
            "description": self.description,
            "reviewer": self.reviewer,
            "model_generated": self.model_generated,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class SemanticValidationReceipt:
    """Result returned by an explicitly configured, trusted comparison adapter.

    Serialized receipts and their hashes are audit data, never authority. Admission
    executes the caller's verifier again. The verifier must check the declared
    method/scope and pin its actual inputs and runtime; this module cannot infer
    correspondence from natural language or authenticate a reviewer.
    """

    evidence_id: str
    evidence_hash: str
    subject_hash: str
    verifier_id: str
    method: str
    scope: str
    source_hash: str
    runtime_hash: str
    result: str  # SUPPORTED, UNSUPPORTED or UNKNOWN; unsupported is not refutation.
    artifact_refs: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {**self.__dict__, "artifact_refs": list(self.artifact_refs)}


SemanticVerifier = Callable[[dict[str, Any], dict[str, Any], SemanticValidationEvidence,
                             tuple[TranslationAssumption, ...]], SemanticValidationReceipt]


def semantic_subject_hash(informal: Any, formal: Any, assumptions=()) -> str:
    """Exact version binding, including source/contract pins carried in metadata."""
    return sha256_hex({"informal": _asdict(informal), "formal": _asdict(formal),
                       "assumptions": [a.to_dict() for a in assumptions]})


@dataclass(frozen=True)
class SemanticValidationViolation:
    code: str
    message: str
    context: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "context": dict(self.context)}


@dataclass(frozen=True)
class SemanticValidationReport:
    status: SemanticValidationStatus
    ok: bool
    violations: tuple[SemanticValidationViolation, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    assumptions: tuple[TranslationAssumption, ...] = ()
    informal_claim_id: str = ""
    formal_claim_id: str = ""
    request: dict[str, Any] = field(default_factory=dict)
    receipts: tuple[SemanticValidationReceipt, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "ok": self.ok,
            "violations": [v.to_dict() for v in self.violations],
            "evidence_refs": list(self.evidence_refs),
            "translation_assumptions": [a.to_dict() for a in self.assumptions],
            "informal_claim_id": self.informal_claim_id,
            "formal_claim_id": self.formal_claim_id,
            "request": deepcopy(self.request),
            "receipts": [r.to_dict() for r in self.receipts],
        }

    def stable_hash(self) -> str:
        return sha256_hex(self.to_dict())


VALIDATION_EVIDENCE_TYPES = {
    "human_review",
    "roundtrip_translation",
    "examples_or_test_cases",
    "counterexample_search",
    "theorem_statement_match",
    "domain_schema_match",
    "source_document_reference",
    "formal_definition_alignment",
}


def validate_claim_translation(
    informal: InformalClaim | dict[str, Any] | None,
    formal: FormalClaim | dict[str, Any] | None,
    *,
    evidence: tuple[SemanticValidationEvidence, ...] = (),
    assumptions: tuple[TranslationAssumption, ...] = (),
    model_generated: bool = False,
    verifier: SemanticVerifier | None = None,
) -> SemanticValidationReport:
    """Run a trusted comparison adapter; evidence labels alone remain PARTIAL.

    The callable is trusted application configuration, never selected from a
    request or imported/executed from evidence metadata. A malicious configured
    verifier remains outside this boundary, like a malicious proof checker.
    """
    informal_data = deepcopy(_asdict(informal))
    formal_data = deepcopy(_asdict(formal))
    assumptions = tuple(assumptions)
    evidence = tuple(evidence)
    violations: list[SemanticValidationViolation] = []
    if not informal_data.get("claim_id") or not informal_data.get("text"):
        violations.append(_violation("informal_claim_missing", "Semantic validation requires an informal claim."))
    if not formal_data.get("claim_id") or not formal_data.get("statement"):
        violations.append(_violation("formal_claim_missing", "Semantic validation requires a formal claim."))
    bad_evidence = [ev.evidence_type for ev in evidence if ev.evidence_type not in VALIDATION_EVIDENCE_TYPES]
    if bad_evidence:
        violations.append(_violation("unknown_validation_evidence", "Semantic validation evidence type is not recognized.", {"types": bad_evidence}))
    if len({ev.evidence_id for ev in evidence}) != len(evidence) or any(not ev.evidence_id for ev in evidence):
        violations.append(_violation("invalid_evidence_identity", "Evidence IDs must be nonempty and unique."))
    request = {"informal": informal_data, "formal": formal_data,
               "evidence": [ev.to_dict() for ev in evidence],
               "assumptions": [a.to_dict() for a in assumptions], "model_generated": model_generated}
    receipts = []
    if violations:
        status = SemanticValidationStatus.REJECTED
    elif not evidence:
        status = SemanticValidationStatus.ADVISORY_ONLY if model_generated else SemanticValidationStatus.MISSING
    elif verifier is None:
        status = SemanticValidationStatus.PARTIAL
        violations.append(_violation("comparison_not_executed", "Evidence labels require an explicitly configured comparison verifier."))
    else:
        subject = semantic_subject_hash(informal_data, formal_data, assumptions)
        status = SemanticValidationStatus.VALIDATED
        for ev in evidence:
            try:
                # Adapter mutations must not alter the request or expected binding.
                receipt = verifier(deepcopy(informal_data), deepcopy(formal_data), deepcopy(ev), deepcopy(assumptions))
            except Exception as exc:
                status = SemanticValidationStatus.PARTIAL
                violations.append(_violation("comparison_unavailable", "Comparison did not complete.", {"error_type": type(exc).__name__}))
                continue
            if not _receipt_matches(receipt, ev, subject):
                status = SemanticValidationStatus.REJECTED
                violations.append(_violation("comparison_binding_invalid", "Comparison receipt is malformed or does not bind these exact inputs."))
                break
            receipts.append(receipt)
            if receipt.result != "SUPPORTED":
                status = SemanticValidationStatus.PARTIAL
                violations.append(_violation("correspondence_not_established", "Comparison did not establish correspondence.", {"result": receipt.result}))
    return SemanticValidationReport(
        status=status,
        ok=status == SemanticValidationStatus.VALIDATED,
        violations=tuple(violations),
        evidence_refs=tuple(ev.evidence_id for ev in evidence),
        assumptions=assumptions,
        informal_claim_id=str(informal_data.get("claim_id", "")),
        formal_claim_id=str(formal_data.get("claim_id", "")),
        request=request,
        receipts=tuple(receipts),
    )


def _receipt_matches(receipt, evidence, subject):
    return (isinstance(receipt, SemanticValidationReceipt)
            and receipt.evidence_id == evidence.evidence_id
            and receipt.evidence_hash == sha256_hex(evidence.to_dict())
            and receipt.subject_hash == subject
            and all(isinstance(x, str) and x.strip() for x in (receipt.verifier_id, receipt.method, receipt.scope))
            and all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x) for x in (receipt.source_hash, receipt.runtime_hash))
            and isinstance(receipt.result, str) and receipt.result in {"SUPPORTED", "UNSUPPORTED", "UNKNOWN"}
            and isinstance(receipt.artifact_refs, tuple) and bool(receipt.artifact_refs)
            and all(isinstance(x, str) and x.strip() for x in receipt.artifact_refs))


def replay_semantic_validation(report, verifier: SemanticVerifier | None = None):
    """Replay serialized comparison requests; a stored VALIDATED is insufficient."""
    current = _report_from_any(report)
    if current.status != SemanticValidationStatus.VALIDATED:
        # Persisted producer booleans cannot override a nonvalidated status.
        return replace(current, ok=False)
    if not current.request or verifier is None:
        return SemanticValidationReport(SemanticValidationStatus.PARTIAL, False,
            (_violation("comparison_not_replayed", "A stored status requires fresh comparison by a configured verifier."),))
    try:
        req = current.request
        fresh = validate_claim_translation(req["informal"], req["formal"],
            evidence=tuple(SemanticValidationEvidence(**ev) for ev in req["evidence"]),
            assumptions=tuple(TranslationAssumption(**a) for a in req["assumptions"]),
            model_generated=req["model_generated"], verifier=verifier)
    except (TypeError, KeyError, ValueError):
        return SemanticValidationReport(SemanticValidationStatus.REJECTED, False,
            (_violation("comparison_request_invalid", "Stored comparison request is malformed."),))
    if fresh.ok and fresh.stable_hash() != current.stable_hash():
        return SemanticValidationReport(SemanticValidationStatus.PARTIAL, False,
            (_violation("comparison_receipt_changed", "Fresh comparison differs from the recorded inputs, method, scope or result."),))
    return fresh


def check_semantic_validation_required(entry: Any, report: SemanticValidationReport | dict[str, Any] | None = None,
                                       *, verifier: SemanticVerifier | None = None) -> SemanticValidationReport:
    data = _asdict(entry)
    has_informal = bool(data.get("informal_claim_id") or data.get("metadata", {}).get("informal_claim_id"))
    claims_solution = bool(data.get("claims_informal_solution") or data.get("metadata", {}).get("claims_informal_solution"))
    current = _report_from_any(report)
    if not has_informal:
        if claims_solution:
            return SemanticValidationReport(SemanticValidationStatus.MISSING, False,
                (_violation("informal_claim_missing", "Claiming an informal solution requires an identified requirement."),))
        return SemanticValidationReport(SemanticValidationStatus.MISSING, True)
    # Even optional documentary metadata must not retain an unchecked VALIDATED.
    current = replay_semantic_validation(current, verifier)
    if claims_solution:
        expected_id = data.get("informal_claim_id") or data.get("metadata", {}).get("informal_claim_id")
        if current.ok and current.informal_claim_id != expected_id:
            current = SemanticValidationReport(SemanticValidationStatus.REJECTED, False,
                (_violation("informal_claim_mismatch", "Comparison is for another informal requirement."),))
    if current.status in {SemanticValidationStatus.MISSING, SemanticValidationStatus.ADVISORY_ONLY, SemanticValidationStatus.PARTIAL} and claims_solution:
        return SemanticValidationReport(
            status=current.status,
            ok=False,
            violations=(_violation("informal_solution_without_validation", "Informal-claim solution requires semantic validation."),),
            evidence_refs=current.evidence_refs,
            assumptions=current.assumptions,
            informal_claim_id=current.informal_claim_id,
            formal_claim_id=current.formal_claim_id,
        )
    if current.status == SemanticValidationStatus.REJECTED and claims_solution:
        return SemanticValidationReport(
            status=current.status,
            ok=False,
            violations=(_violation("semantic_validation_rejected", "Rejected semantic validation blocks claiming the informal statement was solved."),),
            evidence_refs=current.evidence_refs,
            assumptions=current.assumptions,
            informal_claim_id=current.informal_claim_id,
            formal_claim_id=current.formal_claim_id,
        )
    return current


def check_model_translation_not_truth(payload: Any) -> SemanticValidationReport:
    data = _asdict(payload)
    if data.get("model_generated_translation") and data.get("claims_truth"):
        return SemanticValidationReport(
            SemanticValidationStatus.ADVISORY_ONLY,
            False,
            (_violation("model_translation_truth", "Model-generated translations cannot promote truth."),),
        )
    return SemanticValidationReport(SemanticValidationStatus.MISSING, True)


def check_formal_verification_not_informal_solution(payload: Any, *, report=None,
                                                   verifier: SemanticVerifier | None = None) -> SemanticValidationReport:
    data = _asdict(payload)
    current = replay_semantic_validation(report, verifier)
    if current.ok and data.get("claims_informal_solution"):
        request = current.request
        # An admitted comparison for another target must not discharge this one.
        if (data.get("informal_claim") != request.get("informal")
                or data.get("formal_claim") != request.get("formal")
                or data.get("translation_assumptions", []) != request.get("assumptions")):
            current = SemanticValidationReport(SemanticValidationStatus.REJECTED, False,
                (_violation("comparison_target_mismatch", "Provide the exact current claims and assumptions for this comparison."),))
    if data.get("formal_verified") and data.get("claims_informal_solution") and not current.ok:
        return SemanticValidationReport(
            current.status,
            False,
            (_violation("formal_verification_not_informal_solution", "Formal verification alone does not validate the intended informal claim."),),
        )
    return current if data.get("claims_informal_solution") else SemanticValidationReport(SemanticValidationStatus.MISSING, True)


def semantic_validation_report(*args: Any, **kwargs: Any) -> SemanticValidationReport:
    return validate_claim_translation(*args, **kwargs)


def attach_semantic_validation_to_manifest(manifest: Any, report: SemanticValidationReport) -> Any:
    from dataclasses import replace

    return replace(
        manifest,
        informal_claim_id=report.informal_claim_id,
        formal_claim_id=report.formal_claim_id,
        semantic_validation_status=report.status,
        semantic_validation_evidence_refs=report.evidence_refs,
        translation_assumptions=tuple(a.to_dict() for a in report.assumptions),
        validation_report_hash=report.stable_hash(),
        semantic_validation_report=report.to_dict(),
    )


def _report_from_any(value: SemanticValidationReport | dict[str, Any] | None) -> SemanticValidationReport:
    if isinstance(value, SemanticValidationReport):
        return value
    try:
        return _parse_report(value)
    except (TypeError, KeyError, ValueError, AttributeError):
        return SemanticValidationReport(SemanticValidationStatus.REJECTED, False,
            (_violation("comparison_report_invalid", "Stored semantic comparison report is malformed."),))


def _parse_report(value):
    data = _asdict(value)
    return SemanticValidationReport(
        status=SemanticValidationStatus(str(data.get("status", data.get("semantic_validation_status", "MISSING")))),
        ok=bool(data.get("ok", False)),
        evidence_refs=tuple(str(x) for x in data.get("evidence_refs", data.get("semantic_validation_evidence_refs", ())) or ()),
        assumptions=tuple(TranslationAssumption(**x) for x in data.get("translation_assumptions", ())),
        violations=tuple(SemanticValidationViolation(**x) for x in data.get("violations", ())),
        informal_claim_id=str(data.get("informal_claim_id", "")),
        formal_claim_id=str(data.get("formal_claim_id", "")),
        request=deepcopy(data.get("request", {})),
        receipts=tuple(SemanticValidationReceipt(**{**r, "artifact_refs": tuple(r.get("artifact_refs", ()))})
                       for r in data.get("receipts", ())),
    )


def _asdict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if hasattr(value, "to_dict"):
        return dict(value.to_dict())
    if isinstance(value, dict):
        return dict(value)
    return dict(getattr(value, "__dict__", {}))


def _violation(code: str, message: str, context: dict[str, Any] | None = None) -> SemanticValidationViolation:
    return SemanticValidationViolation(code, message, dict(context or {}))
