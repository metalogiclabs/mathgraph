# Coverage trial and equal-evidence comparator

Reuse the in-progress `experiment/nyx-fork-coverage` producer; do not create a
second native runner. This audit consumes its completed qualification, raw logs
and hash-linked history. It is frozen before reading a completed trial result,
but after inspecting the proposed mutations and expected behavior. It is a
known seeded sensitivity study, **not an independently blinded trial**.

The producer is retained in [PR #309](https://github.com/metalogiclabs/mathgraph/pull/309),
source `04ffb3ffa14a5dfd0c34f1ccb8865dc8efdb6616`. Its runner SHA-256 is
`00df52ca5e78bcf328f2c982a93b081da7e4e78215982e5f7ea42c0422ca7f95`.

The agreed distinctions are: broken sampled behavior FAIL; unavailable or
inconclusive native execution UNKNOWN; changed requirement explicit review;
harmless sampled change PASS. Repository-wide adequacy remains unresolved.

Compare with a competent ordinary CI plus indexed ledger, supplied the same
adopted requirements and native observations. Independently reclassify each
named test's process result and reconstruct each stage's verdict. Disagreement
is an audit failure, not permission to silently edit the comparator. A tie
establishes no unique bug detection or time-saving advantage for MathGraph.

The original finite sample's missed seeded VX change must retain its native
nonzero-VX holdout failure. Expanding coverage is a new reviewed requirement
version; success on that expansion is not unseen generalization.

```bash
python examples/assurance_coverage_audit.py --evidence /path/to/completed/trial --out /tmp/coverage-audit.json
```

This audit neither reruns Rust nor makes producer reports into kernel proofs.
No review-time gain is claimed without a separately timed prospective pilot.

## Observed bounded result

The completed native producer record contains 13 history events and 62 native
invocation logs. Original declared cases detect three of four seeded changes.
The VX-times-two change passes those cases, whose X velocities are zero; the
additional positive/negative nonzero-X case fails. Explicitly adopting that
holdout raises sensitivity to four of four on this same seeded panel. Harmless
documentation remains PASS, a native build error remains UNKNOWN, and an
unreviewed coverage expansion is rejected. Repository adequacy stays unresolved.

Reclassifying the native logs reconstructs the same per-claim decisions for an
equally informed ordinary CI plus ledger: TIE. This does not measure reviewer
effort or establish superiority over CI. The holdout was designed after inspecting
the original fixture values; it is not evidence of unseen generalization.

A supplementary local replay stopped after its baseline because an older
installed package lacked the current service's `outcome_status` field. Its
baseline tests passed; the aborted replay is UNKNOWN as a complete experiment
and is not counted in the completed native panel. The frozen audit instead
consumes the completed parallel producer record, avoiding a duplicate runner.
