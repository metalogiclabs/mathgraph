# External aerospace change: ANISE frame handedness

This checks independently authored [ANISE PR #933](https://github.com/nyx-space/anise/pull/933)
against a requirement and 28 input pairs committed before opening its implementation
diff or added tests. The public listing title was visible when selecting it. This is
a prospective public-change experiment, not a blinded trial or a team-operated pilot.
The upstream author, `ubeddulla`, supplied the correction; this is independent
measurement and assurance integration, not a new-bug discovery claim.

## Frozen requirement and API boundary

[Selection contract](https://github.com/metalogiclabs/mathgraph/commit/0b623dcb4cdff5a605cfdaacee6b4fdefea20283)
was committed first. Inspecting only the base API revealed that callers must
explicitly normalize vectors and that only XY, XZ and YZ constructors exist.
[API binding](https://github.com/metalogiclabs/mathgraph/commit/0efb48584c923307d1932b52cf83edf020f93881)
therefore adopted `Unit(Fixed(seed))` arguments and retained the unsupported-variant
record. Neither head implementation nor added tests had been read at that point.
The final frozen contract SHA-256 is
`53a2507734243527e519c77d0588acd93e5645592eed4bda3dc130a962362e1a`.

For each finite, nonzero, perpendicular seed pair, the constructed matrix must
satisfy `transpose(R) R = I` and `det(R) = +1`, within absolute tolerance `1e-10`.
There are 24 signed axis pairs and four oblique/scaled pairs. The native Rust probe
calls the real public constructor and emits the actual matrices. A separate Python
oracle uses scalar determinant and Gram-matrix arithmetic, without ANISE's validity
checker or copied expected matrices. Missing executions and invalid outputs remain
UNKNOWN. This contract does not establish alignment with every intended mission axis.

## Pinned comparison

| Revision | XZ target | XY control | YZ control |
| --- | --- | --- | --- |
| Base `d677715f3827dddf07f6bf7c64a6c49b6c998621` | 0/28 proper rotations | 28/28 | 28/28 |
| Head `d9c5b467ffa4f4bd25b173df38227479ae4c72f6` | 28/28 proper rotations | 28/28 | 28/28 |

These are the observed local qualification results, with receipts retained outside
Git; repeat qualification is defined by the workflow. Base XZ matrices are
orthonormal to about `2.22e-16` but have determinant approximately `-1`: they are
reflections. The head changes the determinant to approximately `+1`. A concrete
case uses primary `(1,0,0)` and secondary `(0,0,1)`; the old matrix flips Y.
Post-run diff inspection confirmed the author's correction and independently added
test express the same right-handedness requirement. The upstream "Run tests"
checks are successful on both pinned revisions; this does not imply their suites
run under our locked dependencies or establish a comparative advantage.

## Reproduce

Install MathGraph in a dedicated Python environment, plus Rust 1.100.1 and
Playwright 1.56.0/Chromium. Use a disposable ANISE checkout. Outputs and the Cargo
target must stay outside it. The runner creates local instrumentation commits;
all external source outside `.mathgraph/` remains byte-identical to its pinned
upstream revision. Upstream default features are used, without a source shim.

```sh
python -m pip install /path/to/mathgraph playwright==1.56.0
python -m playwright install chromium
rustup toolchain install 1.100.1 --profile minimal
export RUSTUP_TOOLCHAIN=1.100.1
export CARGO_TARGET_DIR=/tmp/anise-change-target
git clone --filter=blob:none --no-checkout https://github.com/nyx-space/anise.git /tmp/anise-source
git -C /tmp/anise-source fetch origin d9c5b467ffa4f4bd25b173df38227479ae4c72f6
git -C /tmp/anise-source checkout --detach d677715f3827dddf07f6bf7c64a6c49b6c998621
python /path/to/mathgraph/examples/aerospace_change/run.py \
  --root /tmp/anise-source --output /tmp/anise-change-evidence \
  --lockfile /path/to/mathgraph/examples/aerospace_change/Cargo.lock --browser
```

Raw prospective measurement runs base then head. The installed adoption adapter
requires a passing baseline, so after these measurements the service history
adopts the head, rechecks the base and rechecks the head. The three events preserve
one adopted requirement, while XZ changes PASS -> FAIL -> PASS. The 18 native
invocations include prospective measurements, adoption and fresh service replays.
The browser shows the base/head comparison. A verified incremental Git bundle
retains both instrumented consumers; fetch both external prerequisite commits
before importing it. Generated history, raw observations and hashes are producer
evidence, not independent execution attestation or mission certification.

## Retained unsuccessful attempts

An initial analysis-only build could not compile because other upstream modules
require the default `metaload` feature; its result was UNKNOWN. The successful run
uses unmodified upstream default features on both revisions. A first integration
adapter incorrectly placed changing diagnostics in stable case identity; the
service correctly withheld the base verdict as UNKNOWN. The corrected adapter
keeps input identity stable and retains varying diagnostics in execution receipts.
The failed run, its history and source bundle are retained with the evidence.
Neither correction changed the frozen requirement or fixtures.

Independent-team operation, engineer time saved, representative mission inputs
and operational assurance remain unresolved. Public hosting is separate work.
