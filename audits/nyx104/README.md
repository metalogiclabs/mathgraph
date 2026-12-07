# Nyx: complete 104-prompt accounting with explicit unassessed residuals

This audit uses the canonical candidate catalogue at MathGraph
`074ddb7a3c2905ae6f7bd1552f82504436770e0d`, revision `2026-11-26-r3`,
SHA-256 `f8fad3747ed2360fdf5528861bffb8d7c1188bd77af7ef9abd69a00cdac3144b`.
The subject is our Nyx fork's `fix/614-parquet-frame-fidelity` revision
`7d3253506471a7b9ff58e87fbee50e4a025e0b3f`, not all branches or versions.

`annotations.tsv` is a human-reviewed editorial crosswalk. Each of the 104 IDs
retains a finite facet, applicability context, evidence references, exact residual
and next check. These are not 104 independent detectors or exhaustive failure
families. No row can receive a whole-family PASS.

The local review has 37 BOUNDED facets, six prompt mappings to one observed
timestamp-loss instance, four mappings to the shared seeded coverage gap, and 57
UNASSESSED facets. Every partially assessed row also retains a residual. Formal
proof, mission/physical, institutional and human-utility obligations are not
declared inapplicable merely because this software-only experiment cannot assess
them. Metadata-only capability evidence is not upgraded to native Nyx evidence.

## Existing capabilities reused

- The merged assurance service and its current control-layer tests.
- The actual Nyx 62-invocation seeded panel and source-recovery artifacts from
  source `04ffb3ffa14a5dfd0c34f1ccb8865dc8efdb6616`.
- `examples/assurance_coverage_audit.py`: independent reclassification of those
  same logs; the equally informed CI comparator is a TIE, not another native run.
- The already-existing 104-row dispatcher and five retained profiles at `074ddb7`.
  Running it against Nyx returns five UNKNOWN profiles, 17 UNKNOWN mapped rows and
  87 unsupported rows. Missing L4YAML source/tool assumptions are retained.
- Offline inspection/execution of the two controller policies pinned by default
  branch report/self-service workflows. Both `8fe251a...` and `f42d282...` refuse
  `metalogiclabs/nyx` as `REPOSITORY_NOT_ENABLED`; live worker installation is not
  assessed. The relevant workflows are registered active, which is not a claim
  that their capability is enabled for Nyx.
- Existing Python caller generation, claim-dependency closure, source-pinned
  receipts, uncertainty handling, withdrawal and replay. These are reusable
  mechanisms; they do not supply missing mission intent or a Rust generator.

The retained report/compiler self-tests passed 34 with two native tests skipped.
The selected current control-layer suite passed 120 with six exact-source
documentary integration tests blocked by unavailable external fixture inputs.
Both limitations remain in the evidence rather than being silently excluded.

## Additional actual native observations

`native.py` compiles `roundtrip.rs` against unmodified Nyx export/import source,
with the recorded nonpremium sequence-configuration shim from the merged demo.
Nine selected cases check actual frames, epochs, positions and velocities. Eight
pass; exact fractional-epoch preservation fails: `.123456789` becomes `.123456000`.
This is an observed 789 ns loss, not yet an authorized mission-precision violation.
No required mission tolerance was supplied.

`epoch_precision.rs` then observes eight input fractions. In that finite sample,
microsecond-aligned fractions survive and sub-microsecond remainders are lost.
The serialized UTC string uses the upstream `to_isoformat` call. No general
rounding theorem, operational consequence, propagated-physics result, nonfinite
policy or whole-state preservation is established.

```sh
export RUSTUP_TOOLCHAIN=1.100.1
export CARGO_TARGET_DIR=/tmp/nyx104-target
git clone --filter=blob:none --no-checkout https://github.com/metalogiclabs/nyx.git /tmp/nyx104-source
git -C /tmp/nyx104-source checkout --detach 7d3253506471a7b9ff58e87fbee50e4a025e0b3f
python audits/nyx104/native.py --root /tmp/nyx104-source --out /tmp/nyx104-native --lockfile audits/nyx104/Cargo.lock
python audits/nyx104/native.py --verify-dir /tmp/nyx104-native
```

The source checkout must be disposable and clean. Generated evidence and target
must remain outside it. `--verify-dir` validates actual execution correspondence;
its success is not an assertion that all native test obligations passed. The
existing `assurance-coverage-audit.yml` workflow is extended with this native
evidence job instead of introducing another assurance service.

## Rebuild the full review report

The delivered evidence archive contains `material/evidence-manifest.json` and
the explicitly allowlisted native, control-layer and source-recovery receipts.
The manifest distinguishes their scopes and binds every artifact by SHA-256.
The generated ledger, HTML, CSVs and artifacts stay outside Git.

Fetch the pinned canonical JSON with Git, then render from the extracted package:

```sh
git fetch origin 074ddb7a3c2905ae6f7bd1552f82504436770e0d
git show 074ddb7a3c2905ae6f7bd1552f82504436770e0d:integrations/mathgraph-check-github/catalogue-check-v1/catalogue.json > /tmp/catalogue.json
python audits/nyx104/audit.py --catalogue /tmp/catalogue.json --material /path/to/material --out /tmp/new-nyx104-report
```

Outputs are `audit.json`, `audit.md`, a searchable self-contained `audit.html`,
`all-104.csv` and `unassessed.csv`. The latter lists the 57 entirely unassessed
facets; all 104 rows identify remaining unassessed work.

The whole-family count remains zero. The next external residual is an actual
mission requirement and independently selected engineer/change, with authority,
input domain and measured decision value supplied before testing.
