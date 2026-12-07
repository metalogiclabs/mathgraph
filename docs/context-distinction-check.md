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

## Retained initial result and source-guided extension

Initial subject: `cantools/cantools` at
`53a6c6bd39624bf21c9746cabd24f8de977ab8e0` (unmodified current source).
The initial public-signature panel enumerated `prune_choices`, `strict` and
`sort_signals` (default versus disabled). Its native observations were retained
before enabling the extension below. No issue history or old revision was used.

Source inspection exposed a separate callback path: user-defined signal sort
functions deliberately leave `cache_key` as `None`, but the implementation
still looks up and stores that key. This is a source-guided CANDIDATE, not a
blind discovery by the generic app. Extend the probe with two ordinary local
sorting functions (ascending and descending signal names); keep the same
cached/uncached relation and A/B/A, B/A/B, A/A/A, B/B/B protocols. Do not encode
the suspected wrong result into the evaluator.
