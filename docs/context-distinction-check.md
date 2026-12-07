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

The first extension used local closures. Fresh calls succeeded, but all 12
cached calls raised `AttributeError` while attempting to pickle the callback.
No cache hits occurred in that dimension; the first evaluator conservatively
returned UNKNOWN and retained this failed apparatus route. Preserve that raw
run. Refine the extension into separate module-level (picklable) and local
callback dimensions. The generic evaluator now retains complete differing
outcomes as FAIL even when no cache hit occurs, and requires an actual hit in
the overall panel before accepting any PASS. A correct implementation may
intentionally bypass caching for non-cacheable callbacks. Do not label a generic
mismatch as aliasing unless the observed result equals the other context's fresh
result and both same-context controls pass.

Further source-guided consequence test: the same `None` key also drops input
file identity. Add an `input_file` dimension using one module-level callback
and two DBC files with the same signal names but swapped bit positions. Decode
the independent fixed payload `30 11 00 00 00 00 00 00` and include its named
field values in the public projection. Require fresh A and B to differ and
retain exactly the same mixed-order and same-context protocols. This expands
the measured boundary; it is not part of the original prospective panel.

## Reuse and verification

The installed Check command executes the packaged cantools collector in a
separate native interpreter, then rebuilds its finite verdict and existing
claim-evidence profile. Supply a clean trusted source checkout and its complete
revision. Install its dependencies, including optional `diskcache`, in the
native interpreter selected below.

```bash
mathgraph-assure check-context --root /path/to/cantools --revision FULL_SHA \
  --python /path/to/native/python --out /tmp/context-report
mathgraph-assure check-context --observations /path/to/observations.json \
  --revision FULL_SHA --out /tmp/rebuilt-report
python audits/context_distinction/qualify.py --subject /path/to/frozen-cantools \
  --out /tmp/context-qualification
```

The evaluator is project-independent. A new adapter must construct meaningful
contexts and a public projection; it cannot obtain semantic adequacy from a
cache-key syntax match. It records repeated uncached references, both mixed
orders and same-context controls. Missing calls, unstable references and
non-distinguishing fixtures stay UNKNOWN. A matching other-context reference
with clean controls is an aliasing candidate; an unrelated wrong result or a
same-context failure is classified separately. Real cache hits must occur in
the panel; intentional callback bypass can still preserve the required result.

WARRANTED within the finite local reproduction on the pinned unmodified source:

| Dimension | Original cached comparisons | Local repair |
|---|---:|---:|
| Choice pruning | 12/12 agree | 12/12 agree |
| Strict parsing | 12/12 agree | 12/12 agree |
| Default/disabled signal sorting | 12/12 agree | 12/12 agree |
| Two module-level custom sorters | 10/12 agree; both mixed orders alias | 12/12 agree |
| Two local sorters | 0/12 agree; pickling exceptions | 12/12 agree |
| Two input definitions with one custom sorter | 10/12 agree; both mixed orders alias | 12/12 agree |

For the second input definition, fresh decoding gives `Alpha=17, Zulu=48`.
After the first definition through the shared cache, the same payload gives
`Alpha=48, Zulu=17`. Both same-file controls pass. The local repair skips reads
and writes when no valid cache key was constructed. It preserves the documented
non-cacheable-callback policy rather than inventing a new callback identity.
The original source is replayed after the repair to reproduce the failure.
The frozen upstream cache/sorting test selection passes nine cases on both
versions; these tests alone do not expose the cross-file failure.

The App adapter reuses the existing transport, independently rebuilds the
report and casebook from native observations, requires the complete six-row
inventory, and checks the target PR head and App identity. Its transport is
tested with recorded responses, including changed-head rejection. Subject FAIL
maps to a failing check; finite PASS maps to neutral while owner review is
pending. No live App publication or hosted webhook rollout is claimed. The
native workflow qualifies the implementation and retains raw artifacts; its
green status means the FAIL/PASS/FAIL experiment reproduced correctly.

Generic discovery sensitivity, other project adapters, external owner review,
deployed effects and whole-repository adequacy remain UNKNOWN. No upstream
cantools issue or PR has been submitted by this experiment.

## Live App entry point

The default-branch `check-context-distinction.yml` workflow supports an explicit
live dispatch with `publish=true`, an owned MathGraph PR number and its exact
head. That PR must contain `.mathgraph/context-subject.json` with exactly the
following fields; this example selects the retained failing revision:

```json
{"schema":"mathgraph.context-subject.v1","repository":"cantools/cantools","revision":"53a6c6bd39624bf21c9746cabd24f8de977ab8e0"}
```

The manifest declares the external dependency being assessed. The check is
attached to that acceptance PR and names the cantools revision in its summary;
it does not turn a dependency result into whole-PR correctness.

The live collector resolves the PR declaration and executes that exact cantools
revision afresh, separate from the fixed capability qualification. Unsupported
source layouts or incomplete execution cannot publish a conclusive result.
Native execution runs without App credentials. A separate default-branch
publisher downloads the fresh native artifact, reconstructs its result, checks
the manifest at the current PR head, obtains the existing MathGraph App token
for the owned repository, publishes the check, and independently reads it back.
The saved publication receipt records the check ID, App ID, head, subject,
conclusion, full summary and summary digest. Workflow success requires the real
App check to match the native verdict and identities on readback. The retained
failing revision must yield a failure check in the acceptance experiment.
The supported live entry is this workflow
dispatch; automatic webhook discovery for arbitrary repositories is outside
this rollout.

A reviewed `.mathgraph/context-live-request.json` change on main can dispatch
the same workflow through `context-live-request.yml`. Its strict request names
only an owned PR and exact head; the dispatcher verifies the external subject
declaration before asking GitHub to start the existing main workflow. The
dispatcher has no App key and executes no subject code. Dispatch acceptance,
native execution, publication and independent App readback remain separate
evidence states. This durable entry also works when the browser dispatch form
is unavailable.


The live lifecycle also accepts the owned repair fork `metalogiclabs/cantools`. The exact declared repository and commit travel through checkout, raw observations, independent reconstruction and App publication receipt. Only upstream cantools and this owned fork are allowed. A repaired finite PASS remains neutral in GitHub while independent owner review is pending.
