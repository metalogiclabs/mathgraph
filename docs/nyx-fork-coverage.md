# Does the declared assurance coverage catch every change?

This bounded challenge uses our actual `metalogiclabs/nyx` fork at
`7d3253506471a7b9ff58e87fbee50e4a025e0b3f`, branch
`fix/614-parquet-frame-fidelity`. It runs the three original frame-fidelity sample
tests through the installed MathGraph HTTP service. It then deliberately changes
the exporter and compares declared results with an additional native holdout.
The injected changes are research mutations, not findings against the clean fork.

The original fixtures have zero X velocity. Doubling only exported X velocity can
therefore leave every adopted sample passing. The additional holdout uses X
velocities `+1.25` and `-2.5` km/s and compares actual imported states with the
original states. This input was deliberately selected after examining the fixture
values; it is not a blinded or independent-team trial.

| Seeded behavior change | Original three cases | After explicit holdout adoption |
| --- | --- | --- |
| Historical pre-repair exporter | FAIL | FAIL |
| Removed mixed-frame refusal | FAIL | FAIL |
| Exported Y velocity doubled | FAIL | FAIL |
| Exported X velocity doubled | PASS; undeclared holdout FAIL | FAIL |

These are qualification gates, not evidence until a native run completes.
The original sensitivity must be 3/4; the expanded sensitivity must be 4/4.
The expansion must be rejected without adoption review. A documentation-only
control must PASS, a compiler-error control must remain UNKNOWN, and restoring the
exact repaired exporter must restore PASS. Repository-wide adequacy remains
UNRESOLVED throughout; no sampled PASS is promoted to universal correctness.

## Run

Use a clean disposable fork checkout and Rust 1.100.1. The source, generated
evidence and Cargo target must have separate directories.

```sh
python -m pip install /path/to/mathgraph
export RUSTUP_TOOLCHAIN=1.100.1
export CARGO_TARGET_DIR=/tmp/nyx-coverage-target
git clone --filter=blob:none --no-checkout https://github.com/metalogiclabs/nyx.git /tmp/nyx-coverage-source
git -C /tmp/nyx-coverage-source fetch origin 09ab47dd4233ad3b80efc64479bf5339739b5570
git -C /tmp/nyx-coverage-source checkout --detach 7d3253506471a7b9ff58e87fbee50e4a025e0b3f
python /path/to/mathgraph/examples/nyx_fork_coverage.py \
  --root /tmp/nyx-coverage-source --output /tmp/nyx-coverage-evidence
```

The exact upstream integration-test file, with the additional holdout appended,
is compiled as a small consumer crate against real Nyx. This avoids unrelated
upstream development dependencies and machine-specific linker configuration.
It uses no premium features and retains the same recorded nonpremium sequence
configuration shim as the merged demo. All phases use one dependency lock.
This is not execution of the entire upstream Nyx suite.

The report retains the measured matrix, per-claim results and broader unresolved
scope. Raw native logs retain named-test execution, source commits and input
hashes. A hash-verified service history has 13 accepted events; the rejected
expansion creates no event. An incremental source bundle preserves the synthetic
local research commits relative to the fork prerequisite. Seeded defects are not
pushed to the aerospace fork.

An initial local attempt could not invoke the repository's configured clang
linker, so it produced UNKNOWN, not a behavioral result. The small consumer crate
avoids that configuration without modifying the exporter to repair a test.

The experiment measures sensitivity to these four changes. Other inputs, other
subsystems and defects not represented by adopted requirements remain outside its
evidence. The whole upstream test suite may catch mutations missed by this small
adoption; no comparative coverage advantage is claimed.
