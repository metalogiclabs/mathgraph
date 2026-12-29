# Evidence contract: a deterministic boundary before the AI

The question is not whether AI can interpret flight data. It is whether the data it receives preserves the distinctions needed by a later interpretation.

## Proposed telemetry MCP design

* Keep compact derived flight views for visualization. Label them as views rather than complete evidence.
* Offer a read-only, lossless, paginated source projection with stable ordinal, original timestamp/unit, values, source validity and explicit scope. Keep derived labels separate. Preserve "not recorded" and "recorded invalid" as distinct states.
* Independently qualify a response against a source export. Do not accept a response's self-reported count or digest as independent evidence.
* A verified partial view can establish a witnessed observation, but alone cannot establish absence over omitted positions. A complete view supports pure functions of that projection, not physical-flight truth.

This prototype is an offline comparison, not a production endpoint, signature protocol, certification, or compliance check. A source may itself be incomplete or incorrect. The constraint is scoped to native-decoded field projections from two archived public logs, not all flight fields. ArduPilot EKF1 has no per-row validity flag in this projection; PX4 vehicle_local_position instance 0 preserves v_xy_valid. Binary64 strings preserve the decoder's numerical outputs, including nonfinite representations. Row identities are stream-specific ordinal positions and timestamp scales are not silently conflated.

## Verdicts

| Status | Meaning within the declared source projection |
|---|---|
| VERIFIED_COMPLETE | All source rows in their original order, with exact fields and metadata, regardless of pagination boundaries. |
| VERIFIED_PARTIAL | A declared proper ordered subset; each retained row matches. |
| INVALID | The view, metadata, row identity, order, value or validity does not match the reference contract. |
| UNKNOWN | No independently trusted source projection supplied. |

## Run offline

The standalone verifier accepts a trusted source projection JSON object with scope, source_sha256 and rows (arrays of ordinal, source timestamp, value1 binary64 hex, value2 binary64 hex, recorded validity). A normalized response has manifest, view ("complete" or "partial"), pages (each an array of rows). Construct the expected manifest independently from the trusted source, not from the MCP response itself. Use scope/field definitions and constructors in evidence_contract.py. Each stack needs a source/response normalizer; these shapes are not asserted to be SkyRelay's current schema.

    python evidence_contract.py TRUSTED_EXPORT.json RESPONSE.json

With "-" instead of TRUSTED_EXPORT.json the verifier returns UNKNOWN. Exit codes: 0 verified complete or partial (inspect status), 1 invalid, 2 unknown. No input is transmitted or modified.

## Independent qualification

Install pymavlink==2.4.50 and pyulog==1.4.0 and run contract-qualify.py. The runner fetches the public files pinned by Git blob digest in qualify.py, decodes using native libraries, hashes source bytes, and tests the unchanged contract on both stacks. It exercises pagination, omissions, field and validity preservation, order, duplicates, and source identity. Aggregate counts only are published. The independent oracle compares canonical sequence/set representations on selected controls and changes; exhaustive per-row tests check named expected outcomes. The preceding coverage replay establishes why a lossy projection can change threshold conclusions within its frozen query boundary.

EvidenceContract.lean proves abstract observational sufficiency and omission minimality for unconstrained finite records. This is not formal verification of Python or safety properties.

## Next decisive collaboration

With consent, pair one anonymized recorded export with a corresponding MCP response for the same source snapshot and declared field schema. Normalize both without altering recorded validity, run this offline gate, and compare before/after any API changes. No access or credentials required. A successful match establishes only that the agreed projection survives the observed transport; every other tool requires its own declared scope and conformance fixtures.
