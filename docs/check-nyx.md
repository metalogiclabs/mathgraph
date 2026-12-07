# Nyx in MathGraph Check

The existing Check CLI now supports `mathgraph-assure check-nyx --root DISPOSABLE_NYX --revision FULL_SHA --out NEW_DIRECTORY`. It runs the existing 19 finite frame, configuration and precision probes with frozen expected behavior. It uses the existing fixed-inventory profile to show five explicitly unassessed obligations beside their results. All 24 proposed obligations remain visible. Owner-confirmed N stays zero until independent review is supplied; these placeholders are not a complete mission inventory.

Use a clean disposable public `metalogiclabs/nyx` checkout. The capability supports the pinned fork and exporter-only changes, plus README/docs changes. Other dependency changes return UNKNOWN; their old evidence is not transferred. Preparation reuses the existing nonpremium shim and records an instrumented consumer commit, probe digests, native dependency lock and toolchain. The original subject is not patched in its upstream repository. The current probe inventory is author-proposed, not owner ratified.

The command returns 1 for observed failing finite obligations, 2 for indeterminate/unassessed evidence and 0 only if everything in the inventory passes. The qualification workflow can succeed while the Check report says FAIL: that green workflow establishes complete reproduction, not passing Nyx behavior. Report artifacts retain raw output, per-claim status and an HTML/Markdown review page. The App publisher independently recomputes the projection from raw named-test output before publication. Trust in the execution collector remains necessary.

## Existing App path

`check-pr-selfserve-v2.yml` retains its historical L4YAML repository-dispatch path and adds a Nyx workflow-dispatch entry with exact `nyx_pr` and `nyx_head`. It calls `check-nyx.yml`: a native job executes without App/model credentials; a separate default-branch publisher uses the existing MathGraph Check App identity and transport to publish `MathGraph Check / Nyx export` on the same-repository open fork PR. It validates the current PR head before publication. Failed obligations produce a failure check; unassessed obligations prevent a success check.

The App must have a Nyx installation with checks-write, contents-read and pull-requests-read permissions, and the existing private key secret must be provisioned. Missing permission/installation is a transport limitation, never a native PASS. This change does not redeploy the historical Worker or claim that `@MathGraph -check` webhook commands now route Nyx automatically. The explicit workflow entry is the supported route until that separately deployed boundary is qualified. PR qualification never receives App secrets or publishes on an aerospace PR.

## Source integration

This change integrates qualified sources from #313/#314/#315, preserving main's catalogue. Native probe asset copies in the installed wheel are tested byte-for-byte against their qualified source files; source changes must update both deliberately. Shared Nyx preparation is extracted from the original demo so the installed capability and previous lifecycle replay use the same code.

## Semantic admission

Recognized evidence labels, a reviewer string, a stored `VALIDATED` flag or an imported report hash no longer establish correspondence. A trusted explicitly configured verifier must execute and return an exact-bound receipt; replay is required at solution admission. Receipts include the exact informal/formal claims and assumptions, evidence identity, source/runtime digests, method, scope and artifact references. The verifier remains a trust root, not code selected from report metadata.

The integrated six-state native Lean replay retains proof validity for all exported statements while equivalent guarantees retain full-domain support and both positive-only guarantees lose it. The restricted theorem remains valid in its narrower scope. A separate zero counterexample refutes the broken implementation; missing support alone remains UNKNOWN. No general inference of human intent is claimed.

## Live delivery qualification

The first default-branch dispatch (47786516816) retained an all-UNKNOWN result:
the precision PR also adds `nyx-core/tests/parquet_epoch_fidelity.rs`, outside
the original exporter-only allowlist. This fixture is now admitted only when its
bytes exactly match the already qualified independent probe, and its digest is
recorded. It is not executed as subject-supplied test code. Other changed
dependencies and tests remain unsupported.

That dispatch created App check 146518529260 (neutral, all UNKNOWN), but the
immediate GET returned 404, failing workflow readback. The check was independently
retrieved with the correct App identity. Publication now retries only the read
at most three times; it never retries creation. Persistent transport failure
still fails delivery and does not promote the result.

## Evidence for the five mission obligations

The original 24-obligation inventory, its five mission expectations and its hash remain unchanged. A separate five-test `owner_facets` native panel reports bounded diagnostic evidence. It does not add these tests to the inventory denominator or promote any mission obligation. The trusted publisher reclassifies its raw output and rejects altered diagnostic statuses or deleted owner questions. Incomplete/failed apparatus stays UNKNOWN. A diagnostic assertion failure is retained as FAIL and makes the overall Check fail without relabelling the broader mission requirement as refuted.

| Original obligation | New executable diagnostic | Required mission-owner input |
|---|---|---|
| Precision budget | Eight fractional epochs, maximum absolute integer nanosecond round-trip error | Consumer/mission phase; authoritative time scale, synchronization/leap-second policy; allowed timestamp/position/velocity errors; attributable approval |
| Propagated physics | Native two-body propagation against an analytic circular quarter-orbit; declared GM, radius, integrator tolerance and researcher-selected diagnostic error thresholds | Initial-state domain/uncertainty; actual force/environment models and ephemerides; horizon; events/maneuvers; reference truth and allowed errors |
| Mass and attitude | Nonzero dry and propellant masses through actual export/import | Required dry/propellant/extra mass fields and units; depletion/configuration policy; actual attitude interface, representation, frame, quaternion ordering/handedness, normalization and error budget |
| Nonfinite policy | NaN and signed infinity in position/velocity: accepted values must retain their classification or produce explicit export/import refusal | Per-field/API allow/reject/fallback policy; required diagnostics; downstream behavior, containment and recovery. Preserve-or-refuse does not endorse either option |
| Runtime binding | Explicit TAI instant through UTC serialization, known frame and km/km/s Cartesian values | Actual sensor/message-to-state and requirement-to-monitor mappings; units; frame transformations; clock origin/time scale; sampling, latency and staleness limits; deployed configuration and end-to-end traces |

All five remain UNKNOWN even if every diagnostic passes. The diagnostic propagation thresholds (1 metre position, 1 mm/s velocity) are explicitly finite researcher-selected controls, never silently adopted mission budgets. No mission attitude interface or real sensor/runtime deployment is supplied. The existing semantic-admission replay remains a separate qualification.
