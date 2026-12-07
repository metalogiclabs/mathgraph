# Proposed Nyx Parquet precision contract

The original audit remains unchanged. `native.py` records observed loss, not a
mission requirement. This experiment tests a **proposed stronger contract**:
preserve selected nanosecond epoch instants when serializing UTC Parquet strings.

Hifitime documents `to_isoformat()` as six fractional digits. Nyx's ordinary and
RIC-difference exporters both use it; `Epoch` retains nanoseconds. The patch uses
Hifitime's full `ISO8601_STD` formatter in both places, retaining the existing
`Epoch (UTC)` UTF8 column, UTC conversion and no-suffix spelling, with nine digits.
This changes string width. Acceptance by Nyx owners and other downstream readers
remains unresolved; the selected legacy six-digit file remains readable by Nyx.

## Reproduce

Use a disposable checkout of Nyx at
`7d3253506471a7b9ff58e87fbee50e4a025e0b3f`, Rust/Cargo, and installed MathGraph:

```sh
python audits/nyx104/precision_repair.py --root /path/to/nyx --out /path/outside/nyx
```

The runner reuses the original audit, compatibility shim, independent locked Rust
consumer, production collector and assurance service. No alternative checker
engine or simulated native verdicts are introduced. On a retained original run,
`--original-evidence /path/to/original` verifies its raw receipts and source commit
before extending its consumer; the exporter must still match the pinned blob.

The proposed contract is adopted on the repaired source. The original exporter
is then replayed and the repair restored, retaining the same test definitions,
dependencies and contract: **PASS → FAIL → PASS**. Original three frame controls
and nine audit controls are retained. Native errors, missing tests and
inconsistent exits remain UNKNOWN. Full native logs, Git source bundle, original
loss receipts and integrity-checked service history are external artifacts.

| Evidence | Declared finite boundary |
| --- | --- |
| Ordinary export/import | Eight exact integer-nanosecond fractions at four bases: UTC, pre-Unix, date rollover, TAI input; two states each; exact epochs, frames, position and velocity |
| RIC difference export | Eight fractions; two sampled epochs each; raw UTC column parsed independently |
| Legacy reader | Selected six-digit Parquet file with preserved Arrow metadata; exact selected state fields |
| Original controls | Three frame tests and nine audit tests, unchanged |
| Precision probe | Original eight fractions replayed with zero timestamp deltas after repair |

There are 15 Rust test functions across five assurance claims. Adoption plus
three collected stages executes 20 Cargo test invocations. These are deliberate
known-case checks, not a blind evaluation. A nine-digit formatter is not a proof
of all-input time-scale behavior, physics, mission safety, mass/attitude fidelity,
or stakeholder intent. The service's `outcome_status` stays **UNRESOLVED** even
when its selected checks pass. No general architectural ceiling for LLMs follows.
