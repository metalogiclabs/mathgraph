# Minimum sufficient inquiry

[Engine](engine.py) frozen at fa4814a964736185503a2f2d6655736856c5b31d before adapters. One positive-cost finite game solver. Each JSON line is an array of states. State zero starts. Each state contains [common acceptable actions, queries], and each query contains [integer cost, possible successor IDs]. A policy row is [minimum worst-case cost, zero-based query or null, stop action or null]. A null row rules out any finite guaranteed policy in this graph. Stop as soon as all surviving worlds allow one common action. The representation supports cycles and branching.

The solver finalizes states by increasing cost. A query becomes available when all outcomes have finite cost. Its last finalized child is the most expensive. [Lean](Minimum.lean) proves that a table satisfying the local budget equivalence gives the exact attainable budgets by strong induction. Strictly positive prices make the successor budget smaller. [Proof run](https://github.com/metalogiclabs/mathgraph/actions/runs/52055800303). [Kernel checks](https://github.com/metalogiclabs/mathgraph/actions/runs/52056099992) evaluated 4,377 concrete local Bellman equations via decide +kernel. The bridge from emitted numerals to the abstract game and the Python implementation are outside Lean. [Independent JS](audit.js) reconstructs transitions, evaluates budget thresholds separately, checks optimal choices and simulates every reachable hidden world.

## Qualification

[Blind run](https://github.com/metalogiclabs/mathgraph/actions/runs/52055938776) used random cases generated after freezing, shuffled graph-only input, sealed policies before key retrieval. The solver knows all modeled possibilities but receives no actual world ID or source-domain labels. Same team, separate jobs, no external custodian. Each adapter specifies the available observations, feasible actions and model. The tests use generated contracts. No claims of autonomous extraction, unseen repository selection or robot operation.

| Task | Finite / primary | Correct world replays | Adaptive cheaper | Summed worst costs adaptive / fixed on finite cases |
|---|---:|---:|---:|---:|
| Polynomial signs | 23/24 | 138/138 | 0 | 45 / 45 |
| GNU grep ERE outcomes | 24/24 | 144/144 | 9 | 112 / 121 |
| Grid localization | 24/24 | 96/96 | 6 | 66 / 72 |

Each domain also had three controls. Common action requires zero cost. Incompatible twins and pairwise overlapping action sets with empty joint intersection require refusal. Costs are generated integer weights 1–5 or unit grid steps. Fixed baselines minimize one schedule across all worlds. Simulated grids permit only moves into cells free under every surviving hypothesis.

Case 28 demonstrates the gain. Down leaves either {0,3} or {1,2}. Left resolves the first pair and a second down resolves the second. Two steps suffice versus three fixed. In case 10, x²−3x−3 and −3x−1 have identical signs at all seven integer probes from −3 through 3. At 4 the outputs are +1 and −13. An additional sign probe at 5 separates them. This is post-hoc analysis outside the original menu.

[Stress test](receipts.py) gives each world zero a twin with the same observations and a disjoint required action. In polynomial tasks a vanishing factor preserves every probe. In software a different regex agrees on every probe but flips one target. In the grid a duplicate room needs another identity. All 71 initially finite policies fail on these deliberately adversarial twins. Explicitly admitting them forces all 72 games to refuse. This is a construction, not a natural error rate. Automatic discovery of missing worlds remains open.

[Byte-exact rebuild](https://github.com/metalogiclabs/mathgraph/actions/runs/52056134617) used seed 14177500861347205272. From the repository root with Python 3, GNU grep, Node and Lean 4.19 run in a clean working directory.

```sh
sed 's/^seed=secrets.randbits(64)/seed=14177500861347205272/' research/inquiry/panel.py | python3
python3 research/inquiry/engine.py < graphs > votes
node research/inquiry/audit.js
lean research/inquiry/Minimum.lean
python3 research/inquiry/receipts.py
lean Rows.lean
```

Graphs SHA256 e6f87452ee01ef853272ee0b895631dff44c1fdbb9c22c500cd034018300078d. Votes SHA256 837cdfaf9bbeac0e7cf694359d4e525c6f2923bcde19a430a6db1226c49e7d09.
