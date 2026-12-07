# Context distinctions in MathGraph Check

## Experiment contract, fixed before external source inspection

Objective: transfer the MCAP shared-factory finding to another real project,
using the existing Check CLI, finite casebook and claim-profile machinery.
This is a targeted transfer experiment, not a blinded or exhaustive bug hunt.

Claim: enabling a transparent cache must preserve the public observation of
the same call made without caching, irrespective of preceding calls with other
documented options. A cache is allowed to change performance, not these results.
Project documentation and fixture observations must establish applicability;
a difference alone is a candidate until that contract is checked.

Subject selection: the public cantools automotive CAN database library,
selected because loading a message schema has context-dependent options and
an optional disk cache. Pin its current source before execution. Do not inspect
its issue history to select a known failing revision.

Procedure: enumerate the Boolean loading options in the public signature,
plus the documented default/disabled signal ordering. Construct a small valid
DBC with distinct enum labels and out-of-order signals. For each option pair,
first require repeatable distinct uncached observations. Compare cached and
uncached A/B/A and B/A/B sequences, and same-context controls. Retain rejected
options, nondistinguishing controls, source/runtime identities and failures.
Use a fresh temporary directory for every sequence. Preserve raw observations;
an incomplete run or invalid fixture remains UNKNOWN.

Prediction: an omitted context dimension in a cache key can make a later
result inherit a prior call's semantics. It is not yet established that the
selected source has this defect. A bounded clean result is also useful.

Verification boundary: finite supplied contexts and observed public fields;
no universal detection, deployment impact or owner acceptance is implied.
The adapter supplies project-specific input construction and observation.
The reusable evaluator must not contain cantools-specific failure expectations.
