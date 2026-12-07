"""Replay the unchanged Lean examples through repaired semantic admission.

The trusted callback is scoped to the experiment-declared full-domain contract.
It does not infer the intended formal contract from arbitrary natural language.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from native_witness import probe, sha256
from mathgraph.hashing import sha256_hex
from mathgraph.semantic_validation import (
    FormalClaim, InformalClaim, SemanticValidationEvidence, SemanticValidationReceipt,
    check_formal_verification_not_informal_solution, semantic_subject_hash,
    replay_semantic_validation, validate_claim_translation,
)
from mathgraph_check.warrant_resolution import Claim, Receipt, Route, QualifiedRelation, resolve_graph

CASES = ["baseline", "proof_only", "equivalent", "restricted_only", "changed_zero", "restored"]
EXPECTED = [True, True, True, False, False, True]
FILES = ["Subject.lean", "Contract.lean", "Bridge.lean", "Independent.lean", "Counterexample.lean"]


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def resolve(root, proof, report):
    source = "candidate:" + sha256(root / "Subject.lean")
    target = "requirement:" + sha256(root / "Contract.lean")
    claims = [Claim("candidate", "formal", source), Claim("requirement", "formal", target)]
    receipts = [Receipt("candidate-proof", "formal", source)] if proof["okay"] else []
    routes = [Route("candidate", ("candidate-proof",))] if receipts else []
    relations = []
    if report.ok:
        receipts.append(Receipt("replayed-bridge", "formal", target))
        route = Route("requirement", ("candidate-proof",), ("candidate",), "checked-comparison")
        relations.append(QualifiedRelation("checked-comparison", "formal", source, "formal", target,
            "replayed-bridge", ("replayed-bridge",), route))
        routes.append(route)
    return dict(resolve_graph(claims, routes, receipts, relations=relations).states)


def run(lean, out):
    out = out.resolve()
    if out.is_relative_to(ROOT):
        raise ValueError("generated evidence must remain outside the repository")
    out.mkdir(parents=True, exist_ok=False)
    consumer = out / "consumer"
    consumer.mkdir()
    fixtures = Path(__file__).parent / "fixtures"
    for name in FILES[1:]:
        shutil.copyfile(fixtures / name, consumer / name)
    runtime = {"executable": str(lean.resolve()), "sha256": sha256(lean),
               "version": subprocess.check_output([str(lean), "--version"], text=True).strip()}
    if "version 4.36.0," not in runtime["version"]:
        raise ValueError("use the original Lean 4.36.0 toolchain")
    dump(consumer / "lean-runtime.json", runtime)
    fixed_contract = sha256(consumer / "Contract.lean")
    fixed_bridge = sha256(consumer / "Bridge.lean")
    native_calls, records = [], []
    stale_receipt = None
    for index, case in enumerate(CASES):
        fixture = "baseline" if case == "restored" else case
        shutil.copyfile(fixtures / f"Subject.{fixture}.lean", consumer / "Subject.lean")
        pins = {name: sha256(consumer / name) for name in FILES}
        i = InformalClaim("counter-requirement", "Preserve every natural-number counter, including zero.",
            "EXPERIMENT_DECLARED:Contract.lean", {"formal_contract_sha256": fixed_contract, "bridge_sha256": fixed_bridge})
        text = (consumer / "Subject.lean").read_text()
        statement = text[text.index("theorem candidateGuarantee"):text.index(":= by", text.index("theorem candidateGuarantee"))]
        f = FormalClaim("candidateGuarantee", statement, "Lean 4.36.0", {"source_sha256": pins, "runtime": runtime})
        ev = SemanticValidationEvidence("native-full-domain", "theorem_statement_match")
        proof = probe(consumer, "candidate-proof")
        zero = probe(consumer, "zero-preserved", counterexample=(case == "changed_zero"))

        def verifier(informal, formal, evidence, assumptions):
            before = {name: sha256(consumer / name) for name in FILES}
            if (informal != i.to_dict() or formal != f.to_dict() or before != pins
                    or sha256(lean) != runtime["sha256"] or assumptions):
                raise ValueError("comparison request/source/toolchain no longer matches adopted experiment")
            checked = probe(consumer, "guarantee-evidence")
            after = {name: sha256(consumer / name) for name in FILES}
            if after != before or sha256(lean) != runtime["sha256"]:
                raise ValueError("comparison inputs changed during execution")
            # A failed build/axiom audit is not a proof of a negative statement.
            result = "SUPPORTED" if checked["okay"] else "UNKNOWN"
            if (not checked["okay"] and checked["steps"][-1]["file"] == "Bridge.lean"
                    and checked["steps"][-1]["returncode"] == 1
                    and "Type mismatch" in checked["steps"][-1]["stdout"]
                    and all(s["returncode"] == 0 for s in checked["steps"][:-1])):
                result = "UNSUPPORTED"
            native_calls.append({"case": case, "pins": pins, "native": checked, "result": result})
            return SemanticValidationReceipt(evidence.evidence_id, sha256_hex(evidence.to_dict()),
                semantic_subject_hash(informal, formal, assumptions), "frozen-counter-contract-v1",
                "native_lean_full_domain_bridge", "Experiment-declared formal contract; NL interpretation supplied",
                sha256_hex(pins), sha256_hex({"runtime": runtime, "adapter_sha256": sha256(Path(__file__))}),
                result, ("native-check:" + sha256_hex(checked),))

        labels = validate_claim_translation(i, f, evidence=(ev,))
        report = validate_claim_translation(i, f, evidence=(ev,), verifier=verifier)
        replayed = replay_semantic_validation(report.to_dict(), verifier)
        payload = {"formal_verified": True, "claims_informal_solution": True,
                   "informal_claim": i.to_dict(), "formal_claim": f.to_dict()}
        guard = check_formal_verification_not_informal_solution(payload, report=report.to_dict(), verifier=verifier)
        state = resolve(consumer, proof, replayed)
        stale_reuse = None
        if stale_receipt is not None:
            stale_reuse = validate_claim_translation(i, f, evidence=(ev,), verifier=lambda *args: stale_receipt).to_dict()
        if index == 0:
            stale_receipt = report.receipts[0]
        row = {"case": case, "source_pins": pins, "proof": proof, "zero": zero,
               "labels": labels.to_dict(), "comparison": report.to_dict(), "replayed": replayed.to_dict(),
               "guard": guard.to_dict(), "support": state, "stale_reuse": stale_reuse}
        records.append(row)
        dump(out / (case + ".json"), row)
        print(json.dumps({"case": case, "proof": proof["okay"], "semantic": report.status.value,
            "support": state["requirement"], "zero": zero["observed"]}), flush=True)
    checks = {
        "all_exported_proofs_pass": all(r["proof"]["okay"] for r in records),
        "labels_never_promote": all(not r["labels"]["ok"] for r in records),
        "comparison_matches_frozen_cases": [r["comparison"]["ok"] for r in records] == EXPECTED,
        "replay_matches_frozen_cases": [r["replayed"]["ok"] for r in records] == EXPECTED,
        "guard_matches_frozen_cases": [r["guard"]["ok"] for r in records] == EXPECTED,
        "support_matches_frozen_cases": [r["support"]["requirement"] == "WARRANTED_BOUNDED" for r in records] == EXPECTED,
        "narrow_proofs_remain_supported": all(r["support"]["candidate"] == "WARRANTED_BOUNDED" for r in records),
        "stale_evidence_rejected": all(not r["stale_reuse"]["ok"] for r in records[1:5]),
        "zero_observations_match": [r["zero"]["observed"] for r in records] == [0, 0, 0, 0, 1, 0],
        "separate_refutation_checked": records[4]["zero"].get("counterexample_checked") is True,
        "source_requirement_unchanged": all(r["source_pins"]["Contract.lean"] == fixed_contract and
            r["source_pins"]["Bridge.lean"] == fixed_bridge for r in records),
        "restored_exact_source": records[0]["source_pins"] == records[-1]["source_pins"],
    }
    result = {"status": "WARRANTED_BOUNDED" if all(checks.values()) else "EXPERIMENT_FAILURE",
        "runtime": runtime, "checks": checks, "native_comparisons": len(native_calls),
        "boundary": "Existing frozen synthetic Lean fixtures and experiment-declared interpretation. Configured verifier is trusted; no general NL fidelity, customer ratification or superiority to an equally informed comparator is established."}
    dump(out / "native-comparisons.json", native_calls)
    dump(out / "RESULT.json", result)
    if not all(checks.values()):
        raise AssertionError(checks)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.lean, args.out), indent=2))
