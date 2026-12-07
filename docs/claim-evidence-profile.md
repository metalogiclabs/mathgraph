# Read-only claim evidence profile

This profile counts current recorded support for an explicit inventory. A claim
can enter the inventory while failing or lacking a check. It does not need a
passing adoption baseline. The existing assurance engine remains unchanged.

```sh
python -m mathgraph_check.claim_profile \
  --contract /work/contract.json --observation /work/observation.json \
  --revision FULL_MEASURED_GIT_COMMIT --out /work/profile.json
```

The contract has a `claims` object. Each stable ID needs an `expectation` and may
record Boolean `critical` status. It may retain its declared `boundary` and
other provenance. Its exact bytes define the SHA-256 inventory identity.

An observation names that `contract_sha256`, its measured `revision` and a
`claims` object. Each conclusive claim observation supplies `status` (PASS or
FAIL), `method`, `scope` and `reference`. Missing observations, missing evidence
metadata, a different revision or a different inventory produce UNKNOWN.
Unknown claim IDs and malformed statuses are rejected. A reference is a pointer,
not proof that its contents are true; producers require separate authentication.

An optional `--review` file records `contract_sha256`, a `reviewer`, a review
`reference` and unique `confirmed_claims`. These are recorded review assertions;
the reader must separately establish the reviewer's identity and authority. No
passing observation supplies owner confirmation. Failed and unassessed confirmed
claims remain in the reviewed denominator.

## The report

For each of the proposed and recorded-confirmed inventories:

- Support coverage = supported / total.
- Assessment coverage = (supported + failed) / total.
- Empty denominators yield null percentages, never perfect coverage.

The exact counts, every failed claim and every declared critical failure remain
visible. UNKNOWN cannot hide a known failure on the same source version. Methods
and scopes stay per claim; test results, mutation panels and proofs are not
converted into an ordinal confidence ladder or probability of correctness.

## Native development example

[PR #313](https://github.com/metalogiclabs/mathgraph/pull/313) froze four proposed
Nyx export expectations before executing them on a pinned fork. [Native run
47778562691](https://github.com/metalogiclabs/mathgraph/actions/runs/47778562691)
retains 49 actual Rust invocations, original frame controls, three known seeded
faults and a candidate repair/restoration experiment.

| Frozen proposed inventory | Supported | Failed | Unknown | Support coverage |
| --- | --- | --- | --- | --- |
| Original exporter, four proposed expectations | 3 | 1 | 0 | 75% |
| Candidate sampling repair, same expectations | 4 | 0 | 0 | 100% |

The sampling example has stored epochs at 0, 13 and 47 seconds. Selecting their
full range without a step exports one row in the original source; the proposed
repair exports all three and passes all seven native checks. Restoring the
original exporter reproduces the failing observation. Whether that interpretation
is the governing owner requirement remains a separate review decision.

These percentages describe recorded support for those four proposed expectations.
They establish no full Nyx requirement inventory, independent owner approval,
new-bug novelty, mission assurance or advantage over equally informed CI. When
no confirmed review is supplied, the confirmed denominator remains zero and its
coverage is undefined, alongside the useful proposed-inventory result.

The 104 catalogue prompts are investigation aids; they are not the denominator
of this example. The next comparative gate remains accepted consequential missing
obligations per reviewer-hour on an independently frozen real change.

Run `python -m pytest -q tests/test_claim_profile.py` for the profile's local
aggregation and boundary tests. These do not rerun the Rust experiment.
