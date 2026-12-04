# Replaying a retained grammar proof

The claim concerns the five-character input `&a\n*a` with one actual line feed. The fork expects no whole-input annotated grammar trace. The experiment uses the reviewed Lean witnesses from L4YAML fork revision `9de4a496` and the two original broad-grammar source files from `7966a7fa`.

Issue a serialized proof against the repaired extracted grammar. Keep its bytes fixed while checking four states: a matching build, a source edit before rebuilding, the historical grammar after rebuilding, and a return to the original source and build. Check separately what the kernel accepts against the available compiled imports and what the current source allows MathGraph to reuse. Compile the opposite typed witness independently on the historical grammar.

The source comparison covers project Lean modules, the lakefile, manifest, toolchain file and reviewed witness. The experiment measures the project import objects, selected executable identities, shared Lean library, release pin, proof objects, and exact claim. The hosted runner and installed release are trusted. A changed identity gives a cache miss. Only a fresh successful kernel replay against a matching measured environment can report PASS. This protocol is a qualification experiment on a disposable branch. PR #301 contains the editor features.

## Installed-checker qualification

Two trials of the original serialization route were launched. On run 47236727635 the standalone Lean checker terminated with signal 11 on a matching proof. MathGraph reported UNKNOWN. The follow-up uses fresh Lean elaboration of both reviewed source modules with an exact axiom audit. Timings and portable claims refer to this changed method. It copies and fingerprints the original compiled imports, binds them to the measured project source and release, and enrolls a checker through the installed MathGraph Codex hook. On a source mismatch it invokes the fork's native checker. On an exact return it elaborates the reviewed proof against the retained imports while the live build still describes the historical grammar. Both observations are source-level statements on one adapted fork fixture. Raw binary proof replay remains unqualified.

On run 47238386397 fresh source replay passed against the live build. Enrollment against the relocated object set returned UNKNOWN. The next protocol measures the compiler diagnostic under both a serialization-only import set and the full copied Lean library tree, and accepts enrollment only if source elaboration and the axiom check succeed against the relocated inputs. The full tree is fingerprinted before and after editor replay.

## Qualified result

The installed MathGraph Codex hook checked one grammar claim on the adapted L4YAML fork. GitHub Actions ran experiment commit `38e07673c20190d778862d101e17b6636768b633` with Lean 4.36.0. The claim expects the whole-input trace for `&a\n*a` to be absent. The two editor receipts used different input snapshots. These callbacks were invoked by the experiment. Native model-request delivery is qualified separately in MathGraph PR #301.

| Edit | Pending notification | Settled verdict | Evidence |
| --- | ---: | ---: | --- |
| Restore the historical broad grammar | 0.0734 s | FAIL in 4.7435 s | The changed source invalidated reuse. The native witness proved the trace was present on the already rebuilt historical grammar. |
| Restore the enrolled repaired grammar | 0.0725 s | PASS in 3.0549 s | Lean freshly elaborated the reviewed theorem against the retained library and its approved axioms. The live import objects still matched the historical build. |

Replaying against stale live objects alone accepted the absence proof after the source had become historical. The source comparison rejected this reuse before rebuilding. The historical source then rejected the absence proof and accepted an independently checked presence theorem. The return rebuild took 10.2333 s after the editor had its passing verdict. The initial cold build took 310.4974 s. These are measurements of different operations on one runner.

A copy of 450 serialized object files failed to initialize a Lean interpreter declaration in `L4YAML.CapstoneAttr`. The full copied compiler-library directory, with 1,950 files, passed. Withdrawing one retained object changed the import fingerprint. Changing the toolchain pin or removing a proof object also prevented reuse. The experiment establishes that this full set suffices for the tested source claim. The minimal sufficient subset, portability to another machine, and first-edit model advantage remain open.

[Successful run](https://github.com/metalogiclabs/mathgraph/actions/runs/47240902765) · [Receipts and proof objects](https://github.com/metalogiclabs/mathgraph/actions/runs/47240902765/artifacts/15792540226) · [Executed source](https://github.com/metalogiclabs/mathgraph/tree/38e07673c20190d778862d101e17b6636768b633/experiments). The downloaded artifact's SHA-256 is `0e7caa044bd223a06dcd1acae6d5a41c25fb1872c566ae062892a55ba285c28b`.
