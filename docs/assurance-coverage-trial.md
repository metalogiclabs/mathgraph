# Coverage trial and equal-evidence comparator

Reuse the in-progress `experiment/nyx-fork-coverage` producer; do not create a
second native runner. This audit consumes its completed qualification, raw logs
and hash-linked history. It is frozen before reading a completed trial result,
but after inspecting the proposed mutations and expected behavior. It is a
known seeded sensitivity study, **not an independently blinded trial**.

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
