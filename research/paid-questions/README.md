# When does a better question pay?

Four people can form 15 unlabeled partitions. Six pair comparisons suffice in the worst case. Suppose an installed pair test costs 10 units and a single local observation of three people can compute a Boolean predicate for 11. What should we build?

The optimizer enumerates the truth tables over five possible equality patterns. It fixes the all-distinct answer to false because negating answers swaps the branches, and removes the constant table. It compiles 15 codes on all 24 ordered triples, solves each weighted adaptive search, checks every cell and replays each resulting tree. No English rule was supplied. Code 11 accepts AB only, AC only and all together. It asks whether A shares a team with B or C, including both. Codes 13 and 14 tie by permutation.

## The proof

[Language.lean](Language.lean) gives a recursive feasibility test and proves it equivalent to the inductive existence of a strategy with a stated budget. It certifies 60 for pairs and 42 with code 11. Even mixing all generated questions cannot achieve 41. A bundled read is a stated access assumption. [Price.lean](Price.lean) checks the discovered rule plus pairs at each integer price from 10 to 20. At price 10+g the optimum is 40+2g. At two full reads the benefit disappears.

[Ledger.lean](Ledger.lean) independently computes both setup charges and proves the exact frontier for r repetitions of the same worst-case task.

| Charge | Work units |
|---|---:|
| Generate every site-cell and consider every split at each unique unresolved state per candidate | 217,500 |
| Check each site-cell and replay each policy on all 15 worlds, including leaves | 6,553 |
| Installed pairs over r uses | 60r |
| Full scan, validation and deployment over r uses | 224,053 + 42r |

The minimum is the smaller of the last two rows. Invention first pays at 12,448 uses. At 100,000 uses the saving is 1,575,947 units. This is a planning comparison. Once the search has run its cost is sunk, even if the incumbent is retained.

The optimum is conditional on an installed baseline or the specified full scan. No claim that enumeration is the cheapest possible invention algorithm. Charges are normalized operations, not CPU timings. They exclude proof compilation, the external test harness and constructing the supplied world/observation tables. Lean checks the finite model using native computation. It does not verify the JavaScript interpreter or physical prices. The generic feasibility proof avoids native reflection.

## Prospective transfer

[Protocol](PROTOCOL.md) · [Frozen source](https://github.com/metalogiclabs/mathgraph/tree/4d6526fc1cc826543b16e06d86b62d353f18d094/research/paid-questions) · [First draw and scoring](https://github.com/metalogiclabs/mathgraph/actions/runs/52432719871)

The held-out tasks were generated after freezing the source. Node wrote all predictions before Python evaluated them by bottom-up dynamic programming. The separate oracle checked candidate costs, both ledgers, chosen rule and tree execution on the supplied support. No independent third party, native systems or unknown-purpose inference are involved.

| Batch | Full scan cheaper | Installed cheaper | Impossible |
|---|---:|---:|---:|
| Equality partitions | 3 | 29 | 0 |
| Register decisions | 5 | 27 | 0 |
| Graph decisions | 5 | 27 | 0 |
| Indistinguishable states | 0 | 0 | 32 |
| Sampled team partitions | 0 | 32 | 0 |

Every forecast matched. All 32 larger-team tasks used small supports of 5–9 sampled worlds and ten available triples. Reusing code 11 tied the best candidate on all 32 but never improved execution over pairs. These tests do not establish the optimum for all partitions at those sizes. Economic transfer is conditional. The blind set is now a regression set.

## Reproduction

Use Lean 4.19.0, Node and Python 3. Run from this directory. The GitHub workflow also checks both original file digests.

```sh
node example.cjs
lean -DwarningAsError=true -o Language.olean Language.lean
LEAN_PATH=. lean -DwarningAsError=true Ledger.lean
LEAN_PATH=. lean -DwarningAsError=true Price.lean
python3 generate.py bf6c933d00420064d976eeaf5a79fcdd > tasks.json
node predict.cjs < tasks.json > pred.json
python3 judge.py tasks.json pred.json
node predict.cjs < calibration.json > cal.json
python3 judge.py calibration.json cal.json
```
