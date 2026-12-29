# MathGraph Compiler V8

[Native trial](https://github.com/metalogiclabs/mathgraph/actions/runs/52499674720) · [Frozen benchmark](https://github.com/metalogiclabs/mathgraph/tree/7e24f3a5e847e5ff7204f8bbc678095466bfde25/research/compiler-v8) · [Results](RESULTS.md)

## Policy

V7 found that compiling short-lived graphs could cost more than generic execution. V8 serves a newly normalized graph with the cached generic code descriptor. At a learned visit threshold, it compiles a whole-graph implementation and a V7 row-reuse implementation. It compares both with generic code on a separate pilot image using five timings after warmup and chooses the median winner. It remembers that choice for future normalized equivalents, including descriptions split into smaller rectangles. It never receives the requested lifetime. Caches are process-local. The V7 compiler and host are reused unmodified.

[plan.py](plan.py) reads the two archived [V7 panels](../compiler-v7/RESULTS.md) for each architecture/compiler combination. A visit costs four V7-sized invocations. The native rate is the smaller historical mean of whole-graph and row execution. Discovery is forecast as two whole-graph builds plus 10 ms. These forecasts and the lifetime prior are assumptions. For durations 1, 2, 4, 8, 16, 32, 64 and 128 the respective frequency weights are 128, 64, 32, 16, 8, 4, 2 and 1. Survival weight at visit i sums the frequencies of durations at least i.

## Formal guarantee

For a given backend, the planner has a generic price G, an installed price M, and a one-time discovery price D. At each surviving visit with weight w, compare waiting at wG plus the optimal remaining cost against buying at wD plus the sum of current and remaining weights times min(G,M). Ties wait. Dividing by 255 gives expected nanoseconds under the stated prior. Fixed per-worker overhead independent of the action cancels in this minimization.

[Life.lean](Life.lean) proves the recurrence, attainment and a lower bound against all deterministic delays with arbitrary switching after installation. Only visit count is observed before purchase. [Attain.lean](Attain.lean) explicitly constructs a switching sequence achieving the minimum. [Certified.lean](Certified.lean) checks the four numeric decisions. A two-horizon counterexample in Life shows why exact optimality on every unknown realized lifetime is impossible. This covers a single paid discovery per graph, fixed prices and no eviction or cross-graph price effects. It does not prove noisy pilot rankings, execution times, independence of graphs, machine code semantics or the optimality of the empirical forecast. The implementation records the pilot winner, which can differ from the native rate anticipated by the forecast.

## Qualification

Two blind panels of 16 new blocks from eight known OpenCV Haar models. The sampler excludes all 20-feature blocks used for V7. Seed 613b17146e797926. The first panel draws eight lifetimes of 1–3 visits, four of 4–16, two of 17–48 and two of 64–128. The second draws fourteen of 1–4, one of 5–16 and one of 48–128. These are synthetic lifetimes on shipped features and sample images. They deliberately differ from the prior. A visit means 16,384 batches of 256 positions with repeated inputs. Three holdout images and one pilot image per panel. The trial rotates arm order and checks output against pixel sums. These timings do not represent live traffic or end-to-end detection.

All four arms use canonical keys. Generic memoizes a descriptor. Whole and rows specialize on first use. V8 computes, discovers or remembers. All are charged for a host build, initialization, preparation and execution. V8 includes both builds, pilots, pilot checking and policy loading. Cold V8 also pays the planner and Lean lifetime and deployment checks once per worker. Warm V8 reuses these results but still starts with empty graph caches. The later explicit existence corollary, negative test, historical data collection, dependencies, image preparation and offline audit are outside deployment timing.

The independent Node program enumerates all 129 discovery delays and checks decisions, winners, native result digests and timing sums. A fresh job runs Python accounting over the sealed receipts. All jobs have the same operator. No external human replication.

## Replay

From this directory in a clean checkout with Lean 4.28, curl, Node, Linux, NumPy, Pillow and the compiler installed, run the following. Change the panel to 1 and compiler to clang++ for other configurations. New runs have new timings.

```bash
set -eo pipefail
export LEAN_PATH=.
start=$(date +%s%N)
python3 plan.py
lean -o Life.olean Life.lean
lean Certified.lean
echo $(($(date +%s%N)-start)) > proof.ns
python3 draw8.py 613b17146e797926 0
python3 trial8.py g++
node audit8.mjs
lean Attain.lean
```

To reproduce original totals without a new benchmark, unpack the eight v8-* artifacts beneath receipts, run sha256sum -c seals.sha256 and then python3 rescore.py.
