# Discovering omitted alternatives and experiments

[Prior engine](README.md) · [frozen discovery](discover.py) · [language extension](expand.py) · [adapters](domains.py)

## Contract and chronology

A nominal five-bit configuration, two primitive readings, executable observation and target semantics, and the binary concatenation grammar are supplied. No alternative list, discriminating word, deployment ID or shortest policy is supplied to discovery. This is exhaustive finite model search. The language and feature vocabulary remain human choices. Each configuration flip costs one. Each probe starts afresh and costs its length. Search keeps only alternatives agreeing on the two old readings. An omitted alternative matters when its required decision differs. A zero-cost result means every survivor permits the same answer.

Freeze 386373f3b9f169705760606a71d8290e5d38f30c preceded the first generated cases. One solver across all domains. The original grammar offers 30 words of length one through four. An independent Node program reconstructs observations, checks nearest conflicting edit distance, searches budgets without partition pruning and replays every compatible configuration on solvable instances. A separate job generates models and uniformly samples one compatible hidden deployment each. The policy job receives public models only. The audit job opens the deployments after the plans are sealed. Procedural separation within the same team. No independent external custodian.

[First blind run](https://github.com/metalogiclabs/mathgraph/actions/runs/52079397702) · [Lean](https://github.com/metalogiclabs/mathgraph/actions/runs/52079499074)

| Domain | Gaps | Nearest gap >1 edit | Already sufficient | Resolved by probes | Impossible | Correct hidden answers |
|---|---:|---:|---:|---:|---:|---:|
| Polynomial parity |21|3|3|18|3|21|
| GNU grep |22|5|2|22|0|24|
| Simulated grid |14|3|10|12|2|22|

Each row has 24 cases. Nominal predictions wrong in 27. Discovery gave 67 correct, zero wrong, five refusals. All 1325 compatible-world replays on solvable cases correct. Length five resolved three of the five refusals retrospectively. These three receive no fresh credit. Cases 56 and 64 had competing polynomial evaluations differing only on the target residue, even across the full residue spaces.

Freeze 79787511cde17406fe760023b0390ab82ef1c700 followed the first audit and preceded new cases. The extension tries lengths five then six only if a twin remains. Exclude the target word in software and every congruent target input in math. The original four-symbol budget cap on individual word length is the starting menu. Minimize additional maximum word length, then worst-case cumulative symbol cost within the first adequate menu. No claim of a globally cheapest policy using arbitrary longer words.

[Second blind run](https://github.com/metalogiclabs/mathgraph/actions/runs/52079655441) · [Lean](https://github.com/metalogiclabs/mathgraph/actions/runs/52079729523)

| Domain | Gaps | Nearest gap >1 edit | Already sufficient | Resolved by probes | Required expansion | Correct hidden answers |
|---|---:|---:|---:|---:|---:|---:|
| Polynomial parity |20|6|4|20|1|24|
| GNU grep |23|9|1|23|0|24|
| Simulated grid |11|1|13|11|2|24|

Nominal predictions wrong in 19. All 1403 compatible-world replays correct. The 72 hidden deployments are a subset of these replays. No case-specific changes. In zero-based math case 2, configurations 8 and 24 agree on all old queries yet need different answers at 34. Word 00101 encodes 37 and solves the whole surviving set in five symbols. Grid case 47 uses the same word to simulate right, right, up, right, up. If blocked, run 00111 from the origin. Worst cost 10. Case 69 needs 13. The shared word is incidental.

## Verification boundary

[Math](Witness.lean) · [direct proofs](https://github.com/metalogiclabs/mathgraph/actions/runs/52079922922) · [adaptive indistinguishability](Discovery.lean) · [budget theorem](Minimum.lean)

The kernel checks the generic theorems and 11307 plus 10093 emitted equations including edit minima, with dominated duplicate partitions collapsed for panel two. The independent checker verifies all shorter menus obstructed by twins. Python extraction and the correspondence from the emitted equations to the abstract certificate are outside Lean. A direct residue check initially failed because a manual transcription used -2 instead of +2 for the leading offset of case 64. Corrected to match the sealed model. No change to discovery or scores.

Mathematics uses degree-four polynomials with signed coefficient perturbations and parity of modular evaluation. Software uses five optional regex clauses and native GNU grep over a bounded binary corpus. Robotics uses simulated collision queries on resettable monotone routes with five possible obstacles. The target is route existence. No physical robot or native SLAM test is claimed. Open-world completeness, discovery of the edit grammar, and novel observation modalities remain open.

## Replay

In separate clean directories from the repository root, replace the seed line of fresh.py via sed as in [the earlier replay](README.md). Use seeds 13489839938461023470 and 1234524346986951192 respectively. Run lock.py or expand.py to stdout redirected to plans, then node discovery-check.js or node expand-check.js. All scripts are in research/inquiry. Running discovery-rows.py or expand-rows.py emits Rows.lean for Lean 4.19. Local reconstruction matched public.json, secret.json and plans byte for byte.

Plan SHA256 values in order

- 6f09872927fb8e41141fe7fd3b4bb3605264ce76e411a543f3ea33b5139ba7e2
- cf338e559c03658ccf491d43db267e8e0306b9597fe113c956c4bd604eed47d2
