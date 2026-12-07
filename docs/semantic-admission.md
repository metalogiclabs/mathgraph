# Checked semantic admission

`validate_claim_translation` no longer promotes an evidence label to `VALIDATED`.
All eight recognized evidence types, including `human_review`, require a trusted
application-configured `verifier` callable. Request metadata never selects,
imports or executes a verifier.

The callable receives the exact informal claim, formal claim, evidence and
translation assumptions. It must check correspondence within its declared scope
and return a `SemanticValidationReceipt` binding those versions to its method,
source/runtime hashes, result and artifact references. A Boolean, recognized
label or producer-provided `checked` flag is insufficient. The application owns
verifier selection, requirement adoption, source freshness, toolchain trust and
reviewer authentication. A malicious configured verifier is outside this API's
boundary. Hashes bind inputs and detect changes; they do not establish authority.

`SUPPORTED` can validate this exact comparison. `UNSUPPORTED`, `UNKNOWN`, missing
verification and tool failures remain nonpromoted (`PARTIAL`). Unsupported
correspondence is not a refutation of the intended requirement. Invalid bindings
are `REJECTED`. Model output may be a candidate input; verification must come from
the configured checker, not its asserted confidence.

Serialized reports are audit records. `replay_semantic_validation(report,
verifier)` invokes the configured verifier again and checks the recorded receipt
against that fresh result. A changed claim, assumption, method, scope, source or
runtime needs a fresh comparison/adoption. Producer `ok` and `VALIDATED` labels
cannot supply this replay.

## Existing callers

- Named human-review labels without a review adapter now return `PARTIAL`.
- `check_formal_verification_not_informal_solution` requires `report` and
  `verifier`, plus exact current `informal_claim`, `formal_claim` and optional
  `translation_assumptions` in its payload. A bare status is refused.
- `attach_semantic_validation_to_manifest` retains the complete replay request
  and receipts. Historical manifests remain readable; the empty added field is
  omitted from serialization so their stable hashes are unchanged.
- Lawbook admission of an informal-solution claim requires a configured
  `semantic_verifier`, matching report hash/claim IDs/assumptions/evidence refs,
  a comparison source hash among the manifest's checked artifact hashes, and
  fresh semantic replay. Formal-only evidence keeps its existing route.
- The canonical finite-countermodel demo supplies an explicit, narrow mapping
  and reruns its finite checker. It does not claim automatic natural-language
  understanding or authenticated external review.

## Unchanged Lean controls

`audits/guarantee_drift` retains the previously qualified Lean files and native
witness byte-for-byte. `ORIGINAL_PROTOCOL.md` describes that earlier unmodified
main experiment; the new `admission_replay.py` tests the repaired API.

```sh
python audits/guarantee_drift/admission_replay.py \
  --lean /path/to/lean-4.36.0/bin/lean --out /path/outside/repo
```

The experiment-declared requirement and bridge remain fixed: preserve every
natural counter, including zero. Original, different-proof, equivalent-expression
and restored states retain support. Both positive-only theorems remain valid in
their own scope but cannot establish the full-domain requirement, which becomes
UNKNOWN. The zero-to-one implementation has a separate native refutation.

This is a scoped, supplied formal contract. Neither automatic interpretation of
arbitrary intent nor owner/customer ratification follows. The installed Lean
distribution and its standard library are trusted; compiler identity and named
axiom reports are recorded, not publisher-signature qualification. An equally
informed native comparator can make the same distinctions.
