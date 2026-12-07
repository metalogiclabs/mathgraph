"""Replayable evidence manifest for accepted MathGraph terminal entries."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from mathgraph.certificates import TerminalForm
from mathgraph.hashing import sha256_hex
from mathgraph.semantic_validation import SemanticValidationStatus


@dataclass(frozen=True)
class EvidenceManifest:
    claim_id: str
    terminal_form: TerminalForm
    evidence_type: str
    verifier_boundary: str
    artifact_hashes: tuple[str, ...]
    replay_instructions: tuple[str, ...]
    artifact_paths: tuple[str, ...] = ()
    command_contract_hash: str = ""
    claim_data: dict[str, Any] = field(default_factory=dict)
    witness: dict[str, Any] | None = None
    theorem_name: str = ""
    obstruction_id: str = ""
    provenance: tuple[str, ...] = ()
    informal_claim_id: str = ""
    formal_claim_id: str = ""
    semantic_validation_status: SemanticValidationStatus = SemanticValidationStatus.MISSING
    semantic_validation_evidence_refs: tuple[str, ...] = ()
    translation_assumptions: tuple[dict[str, Any], ...] = ()
    validation_report_hash: str = ""
    semantic_validation_report: dict[str, Any] = field(default_factory=dict, kw_only=True)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self) -> None:
        object.__setattr__(self, "terminal_form", _terminal(self.terminal_form))
        object.__setattr__(self, "artifact_hashes", tuple(str(x) for x in self.artifact_hashes))
        object.__setattr__(self, "replay_instructions", tuple(str(x) for x in self.replay_instructions))
        object.__setattr__(self, "artifact_paths", tuple(str(x) for x in self.artifact_paths))
        object.__setattr__(self, "claim_data", dict(self.claim_data or {}))
        object.__setattr__(self, "provenance", tuple(str(x) for x in self.provenance))
        object.__setattr__(self, "semantic_validation_status", _semantic_status(self.semantic_validation_status))
        object.__setattr__(self, "semantic_validation_evidence_refs", tuple(str(x) for x in self.semantic_validation_evidence_refs))
        object.__setattr__(self, "translation_assumptions", tuple(dict(x) for x in self.translation_assumptions))
        object.__setattr__(self, "semantic_validation_report", deepcopy(self.semantic_validation_report))
        validate_evidence_manifest(self)

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "terminal_form": self.terminal_form.value,
            "evidence_type": self.evidence_type,
            "verifier_boundary": self.verifier_boundary,
            "artifact_hashes": list(self.artifact_hashes),
            "artifact_paths": list(self.artifact_paths),
            "command_contract_hash": self.command_contract_hash,
            "claim_data": dict(self.claim_data),
            "witness": dict(self.witness or {}),
            "theorem_name": self.theorem_name,
            "obstruction_id": self.obstruction_id,
            "provenance": list(self.provenance),
            "informal_claim_id": self.informal_claim_id,
            "formal_claim_id": self.formal_claim_id,
            "semantic_validation_status": self.semantic_validation_status.value,
            "semantic_validation_evidence_refs": list(self.semantic_validation_evidence_refs),
            "translation_assumptions": [dict(x) for x in self.translation_assumptions],
            "validation_report_hash": self.validation_report_hash,
            **({"semantic_validation_report": deepcopy(self.semantic_validation_report)} if self.semantic_validation_report else {}),
            "replay_instructions": list(self.replay_instructions),
            "created_at": self.created_at,
        }

    def stable_hash(self) -> str:
        data = self.to_dict()
        data.pop("created_at", None)
        return sha256_hex(data)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceManifest":
        return cls(
            claim_id=str(data.get("claim_id", "")),
            terminal_form=_terminal(data.get("terminal_form", "")),
            evidence_type=str(data.get("evidence_type", "")),
            verifier_boundary=str(data.get("verifier_boundary", "")),
            artifact_hashes=tuple(data.get("artifact_hashes", ()) or ()),
            artifact_paths=tuple(data.get("artifact_paths", ()) or ()),
            command_contract_hash=str(data.get("command_contract_hash", "")),
            claim_data=dict(data.get("claim_data", {}) or {}),
            witness=dict(data.get("witness", {}) or {}),
            theorem_name=str(data.get("theorem_name", "")),
            obstruction_id=str(data.get("obstruction_id", "")),
            provenance=tuple(data.get("provenance", ()) or ()),
            informal_claim_id=str(data.get("informal_claim_id", "")),
            formal_claim_id=str(data.get("formal_claim_id", "")),
            semantic_validation_status=_semantic_status(data.get("semantic_validation_status", SemanticValidationStatus.MISSING.value)),
            semantic_validation_evidence_refs=tuple(data.get("semantic_validation_evidence_refs", ()) or ()),
            translation_assumptions=tuple(data.get("translation_assumptions", ()) or ()),
            validation_report_hash=str(data.get("validation_report_hash", "")),
            semantic_validation_report=dict(data.get("semantic_validation_report", {})),
            replay_instructions=tuple(data.get("replay_instructions", ()) or ()),
            created_at=str(data.get("created_at", datetime.now(timezone.utc).isoformat())),
        )


def validate_evidence_manifest(manifest: EvidenceManifest) -> None:
    missing = []
    if not manifest.claim_id:
        missing.append("claim_id")
    if not manifest.evidence_type:
        missing.append("evidence_type")
    if not manifest.verifier_boundary:
        missing.append("verifier_boundary")
    if not manifest.artifact_hashes:
        missing.append("artifact_hashes")
    if not manifest.provenance:
        missing.append("provenance")
    if not manifest.replay_instructions:
        missing.append("replay_instructions")
    if manifest.artifact_paths and len(manifest.artifact_paths) != len(manifest.artifact_hashes):
        missing.append("artifact_paths/hash_count_match")
    if manifest.terminal_form == TerminalForm.FINITE_COUNTERMODEL and not manifest.witness:
        missing.append("witness")
    if manifest.terminal_form == TerminalForm.VERIFIED_PROOF and not manifest.theorem_name:
        missing.append("theorem_name")
    if manifest.terminal_form == TerminalForm.NAMED_OBSTRUCTION and not manifest.obstruction_id:
        missing.append("obstruction_id")
    if missing:
        raise ValueError(f"evidence manifest missing required fields: {', '.join(missing)}")


def _terminal(value: Any) -> TerminalForm:
    if isinstance(value, TerminalForm):
        return value
    return TerminalForm(str(value))


def _semantic_status(value: Any) -> SemanticValidationStatus:
    if isinstance(value, SemanticValidationStatus):
        return value
    return SemanticValidationStatus(str(value))
