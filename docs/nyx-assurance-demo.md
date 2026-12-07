# Nyx frame preservation through assurance history

The demo carries three original [Nyx #615](https://github.com/nyx-space/nyx/pull/615)
regressions through the installed MathGraph service. It tests the actual Rust
exporter and importer. The service stores producer assertions and their lineage;
the native witnesses run on the producer, not in the server.

| Stage | Homogeneous control | Mixed frames | Filtered rows |
| --- | --- | --- | --- |
| Repaired upstream exporter | PASS | PASS | PASS |
| Historical exporter substituted | PASS | FAIL | FAIL |
| Exact repair restored | PASS | PASS | PASS |
| Reviewed rejection-only requirement, with additional test | PASS | PASS | PASS |
| Filtered-case evidence withdrawn | PASS | PASS | UNKNOWN |
| Fresh native replay | PASS | PASS | PASS |

This table is the expected qualification, not evidence of a completed run. A
successful `qualification.json`, native logs and verified exported history from
the workflow establish the bounded result for that run. An unreviewed requirement
change must be rejected without creating a history event. Browser qualification
checks the review page shows all six records and the two changed claim verdicts.

## Run it

Use a disposable clean Nyx checkout: the demo intentionally commits instrumentation
and changes the exporter in it. Do not point it at your working research checkout.
The three upstream tests remain byte-identical for the first three stages. The
last stage appends a new rejection-only witness and changes the mixed-frame
requirement from “preserve or reject” to “reject”; it requires explicit review.

```bash
python -m pip install . pytest playwright==1.56.0
python -m playwright install chromium
git clone https://github.com/nyx-space/nyx.git /tmp/nyx-assurance-source
git -C /tmp/nyx-assurance-source checkout --detach 7d3253506471a7b9ff58e87fbee50e4a025e0b3f
python examples/nyx_assurance_demo.py --root /tmp/nyx-assurance-source --output /tmp/nyx-assurance-evidence --browser
```

Rust and Cargo are prerequisites. The first build can take several minutes.
The run archives the dependency lock and toolchain versions. It selects exactly
one named Rust test per claim. Compile failures, timeouts, zero selected tests,
unexpected output and mismatched exits remain UNKNOWN; they cannot manufacture
a failed reasoning example or a passing result.

## Verification boundary

The exporter comes from repaired revision
`7d3253506471a7b9ff58e87fbee50e4a025e0b3f`, blob
`e80a17db6babf8691343786fe7aa3353b7446302`. The regression substitutes only the
exporter file from `09ab47dd4233ad3b80efc64479bf5339739b5570`.
The three original tests are blob `639a814c4d75365ee9ec0a118f7a8f092cd40e57`.
Synthetic local Git commits identify the instrumented consumer states; they are
not represented as upstream Nyx commits. A verified incremental `consumer.bundle`
retains all four synthetic commits (six assurance events) and their changed source, with the pinned Nyx
revision as prerequisite. Fetch it into a Nyx clone with
`git fetch /path/to/consumer.bundle HEAD`; every receipt's source commit can then
be inspected or checked out. The report retains its SHA-256 hash.
Tests are fresh at adoption and every
observation. All stages share the same dependency lock and a narrowly recorded
nonpremium build shim in `dynamics/sequence/config.rs`; it does not alter the
trajectory exporter or importer. No premium feature is enabled.

Each stage publishes through the authenticated HTTP API, retaining a hash-linked
history. A backup is reopened and its head compared, and the export is verified
against the retained head. Credentials and database files are excluded from the
public CI artifact. Artifact hashes protect integrity, not the truth of arbitrary
producer reports.

The broader mission purpose remains unresolved in the contract even when the
three finite claims PASS. These examples establish neither a universal trajectory
theorem nor mission safety, independent customer adoption, external hosting, or
the historical propagated 8,922 km discrepancy. That physical experiment has a
separate verification boundary and is not rerun by these sample regressions.

Per-claim case declarations select the actual named Rust witnesses. Withdrawing
only the filtered case makes only that claim UNKNOWN; fresh native replay restores
its support. A requested, unmeasured Git revision remains UNKNOWN for all claims
in both the HTTP API and browser. The adopted requirement stays unchanged during
withdrawal and replay. These checks consolidate the additional coverage from
PR #307 into this single demo.

The next prospective pilot should name a downstream consumer, agree its frame
requirement before the change, and compare MathGraph's decision with the existing
CI decision on an unseen change.
