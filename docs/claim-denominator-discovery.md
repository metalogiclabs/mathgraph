# Candidate claims before adoption

`python -m mathgraph_check.claim_discovery` collects source documentation for
review before a team adopts executable expectations. It reads Rust `///` blocks,
Python AST docstrings and Markdown/text paragraphs. Subject code and examples
are never executed. Every output is CANDIDATE / UNASSESSED with a pending owner
decision, acceptance criterion, conditions and evidence links. It does not edit
the assurance service or its adopted requirements.

The existing semantic-intake module handles advisory mathematical text, and
call discovery can derive witnesses from selected trusted Python examples.
This adapter adds software-document locations and measured source hashes while
keeping the same advisory boundary. It does not establish semantic entailment.

```sh
python -m mathgraph_check.claim_discovery \
  --root /work/nyx \
  --path nyx-core/src/io/mod.rs \
  --path nyx-core/src/md/trajectory/traj.rs \
  --repository metalogiclabs/nyx \
  --revision 09ab47dd4233ad3b80efc64479bf5339739b5570 \
  --adopted-manifest /work/adopted-manifest.json \
  --out /work/candidate-review.json
```

The revision is a caller-supplied label. File SHA-256 and Git blob SHA-1 values
are measured; a trusted collector must separately bind them to that revision.
Duplicate normalized paths are rejected. An existing report is never overwritten.
Parsing failures remain visible UNKNOWN extraction issues. Rust recognition is
lexical, not a complete Rust parser. Standalone undocumented API signatures,
live issue/PR retrieval, semantic deduplication and owner review are not automated.

## Retrospective Nyx development example

Two files at the pre-change revision above yielded **39 documentation blocks**,
zero source errors and **zero accepted new claims**. Their Git blob identities
were checked against pinned GitHub reads before extraction:

| Source | Git blob SHA-1 |
| --- | --- |
| `nyx-core/src/io/mod.rs` | `31c7e18b12361b84399d99d36d325702010b2ca3` |
| `nyx-core/src/md/trajectory/traj.rs` | `2bf034cbf41e83b50974b5aadf291a5dff63af65` |

Author review shortlisted six `ExportCfg` field descriptions. This review is
separate from extraction. Comparison inspected only the three adopted native
frame regressions at `7d3253506471a7b9ff58e87fbee50e4a025e0b3f`, test blob
`639a814c4d75365ee9ec0a118f7a8f092cd40e57`, not the full Nyx test suite.

| Candidate promise | Location in `io/mod.rs` | Existing adopted-check boundary |
| --- | --- | --- |
| Configured fields; default fields | 56 | Default round-trip exercises coordinates; custom field selection has no explicit assertion |
| Start epoch; default trajectory start | 59 | One selected-epoch case and one default two-state fixture; broader boundaries unassessed |
| End epoch; default trajectory end | 62 | Same finite examples; broader boundaries unassessed |
| Default exports every stored state | 65 | Two uniformly spaced states; irregular spacing unassessed |
| Store additional Parquet metadata | 68 | User metadata is neither supplied nor asserted |
| Append a timestamp when enabled | 71 | Timestamp option is neither enabled nor asserted |

These are candidate gaps relative to the adopted panel. No requirement has been
ratified, native fault injected, new defect discovered, whole-suite omission
established or detection advantage measured. The relevant baseline and fault
were already known to the author; pre-change input files do not make this blind.

Extractor SHA-256: `8ae40c06093657b9b32be11808fdf294e2c55d97a2c63c4604537598fa22df59`.
Candidate report SHA-256: `75e669cf0bf6e78998791f425715bd21c6f9d7b52497b62893969860570d87bf`.
Generated review data stays in the evidence archive, outside this repository.

## Next decisive measurement

Freeze an independent owner's applicable obligations before an unseen change.
Compare unaided review with candidate-assisted review using the same source
access and time budget. Measure accepted, consequential missing obligations per
reviewer-hour, while retaining false leads, duplicates and review cost. Candidate
count alone earns no benefit claim. Missing undocumented requirements need an
owner, usage or hazard source; a documentation scan cannot establish completeness.

Keep verdict, evidence method, fault sensitivity, applicability and freshness
separate. Mutation adequacy depends on the chosen faults, and a proof depends
on its statement, assumptions and implementation correspondence. Neither is a
universal ordinal confidence tier.

Run the adapter's tests and existing service/casebook/dependency regressions:

```sh
python -m pytest -q tests/test_claim_discovery.py tests/test_assurance_service.py \
  tests/test_mathgraph_casebook.py tests/test_mathgraph_claim_impact.py
```
