# A real aerospace requirement through assurance history

This demo executes Nyx's Rust Parquet exporter and importer and feeds their actual
observations through the installed MathGraph CLI and HTTP service. It replays the
accepted reference-frame contract of [Nyx #615](https://github.com/nyx-space/nyx/pull/615).

Three claims use the same two-state fixture geometry as that accepted change:

* A filtered export/import retains the selected row's frame, position and velocity.
* A mixed-frame export is explicitly refused under the one-frame-per-table format.
* A homogeneous round trip retains both states' frames, positions and velocities.

The probe compares the imported states against the actual selected source state.
It does not substitute a Python exporter or a prewritten PASS result.

## Reproduce

Use Python 3.10+ and Rust 1.100.1. Install the reviewed MathGraph revision in a
dedicated environment. The trial creates a local branch in a clean Nyx checkout;
use a disposable clone. Keep generated work and the Cargo target outside it.

```sh
python3 -m venv /tmp/nyx-assurance-env
/tmp/nyx-assurance-env/bin/pip install /path/to/mathgraph
git clone --filter=blob:none --no-checkout https://github.com/nyx-space/nyx.git /tmp/nyx-assurance-source
git -C /tmp/nyx-assurance-source checkout --detach 71e31c137bfe2fea641a21455febb84c936fc409
/tmp/nyx-assurance-env/bin/python /path/to/mathgraph/examples/nyx_assurance/run.py \
  --nyx /tmp/nyx-assurance-source \
  --directory /tmp/nyx-assurance-results \
  --target /tmp/nyx-assurance-target \
  --lockfile /path/to/mathgraph/examples/nyx_assurance/Cargo.lock
```

The directory must not already exist. Cargo fetches the locked public dependencies.
The upstream default features are used; consult Nyx's AGPL and premium-feature
license terms before reproducing or distributing linked binaries. The probe is
AGPL-3.0-or-later. This repository stores no Nyx binary or replacement license for
third-party software. Cargo is invoked outside the consumer to avoid inheriting
its platform-specific linker configuration.

## Required outcomes

| Recorded event | Filtered frame | Mixed-frame refusal | Homogeneous control |
|---|---|---|---|
| Accepted baseline | PASS | PASS | PASS |
| Historical exporter | FAIL | FAIL | PASS |
| Accepted repair restored | PASS | PASS | PASS |
| Filtered-case evidence withdrawn | UNKNOWN | PASS | PASS |
| Fresh native replay | PASS | PASS | PASS |

The historical exporter is read byte-for-byte from the accepted PR's base
`09ab47dd4233ad3b80efc64479bf5339739b5570`. The runner verifies that this changes
only the accepted correction and its comment. Repair restores the accepted merge's
exporter bytes. The probe, fixtures and expected observations remain unchanged
across regression and repair. All source trees are locally committed and clean.

The runner additionally checks an unmeasured Git revision yields UNKNOWN, that the
requirement version did not change during regression, and that five retained
events export and pass hash-chain verification. An installed-service backup is
created. Each witness invocation runs Cargo with the locked dependencies, retains
raw stdout/stderr, and records the executable hash. Build and malformed-output
errors remain UNKNOWN. Assertions use explicit exceptions and remain active under
Python optimization.

## Review and evidence

`qualification.json` is the small result receipt. `history.json` is the complete
exported service history. `regression-diff.json` shows the unchanged requirement
and changed observations. The numbered `native-observations/` files retain the
native outputs, exit codes and hashes. `nyx-source.bundle` preserves the local
research revisions relative to the accepted upstream merge; fetch that prerequisite
before using the bundle. The source contains no unrelated compatibility shim.

Run `review.py --directory RESULTS --screenshot PATH` with Playwright/Chromium
installed to qualify and capture the actual service review page. It checks the
historical regression comparison and unmeasured revision behavior.

The database, backup, local witness state and `review-private.json` are private
working data. Do not publish them. The CI workflow uploads only the explicit
receipt/history/native-output/source-bundle allowlist, excluding credentials.

## Exact boundary

This is a finite, real-library reproduction and integration qualification.
The history retains unresolved universal correctness, mission adoption, flight
safety and independent-team benefit. The service records authenticated producer
observations; it is not an independent execution attestor. A preserved checksum
does not establish a valid requirement or transform these tests into a theorem.

The next external evaluation is whether an aerospace engineer can use this record
to identify the affected requirement and necessary reassessment with less effort.
