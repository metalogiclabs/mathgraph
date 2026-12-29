# MathGraph Compiler V4

[First run](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172) at 58ada29c0761ff7b3f7ad45accb4e8529c20dffa. The optimizer, fixed priors, selector, cohorts and cost accounting preceded the seed ce2f6e369c1afbd4. Keep the same seed on repairs. [V3](../compiler-v3/RESULTS.md) motivated measuring marginal cost against direct specialization. This version searches schedules for the directly specialized arithmetic, without running V3 factor synthesis.

## Decision problem

One instance is a batch of 256 positions. Reuse R counts positions, not batches. The direct pilot median over nine timings of 16,384 positions gives projected total runtime W in integer ns. F is a fixed 100 ms prior per extra variant. Choose the smallest minimizing budget from

- Stop at W
- Try one variant at 0.94 W + F
- Try two variants at 0.91 W + 2 F

These are assumptions about expected benefit. Lean proves the exact optimizer for these three prices, including the stop threshold 6 W ≤ 100 F. Once search costs are sunk, choose the least pilot time among tried variants, penalizing each alternative by 3% and preferring earlier variants in ties. Lean checks feasibility and optimality for this second objective too. The two proofs do not imply a globally optimal adaptive policy under real timing uncertainty. Every concrete pair of choices is checked using Lean decide and independently recomputed by Node from recorded pilot medians. Neither proof covers native semantics or hardware latency.

## Trial

The [libaom](https://github.com/arthenica/libaom/blob/402e264b94fd74bdf66837da216b6251805b4ae4/av1/common/resize.c) cohort samples 25 unused downscale shapes from V3's pool. The other cohort draws 25 blocks of 16 upright Haar features from each of three [OpenCV 4.11 models](https://github.com/opencv/opencv/tree/4.11.0/data/haarcascades). Starting offsets are distinct and blocks may overlap. Feature responses precede normalization, thresholding and cascade rejection. This measures production-derived kernels. Deployment traces, entire applications and independent human qualification are outside scope.

Direct loops fully specialize every output with identical layout and restrict qualifiers at -O3 -march=native. AV1 alternatives disable compiler vectorization or split outputs in two. Haar alternatives split loops into groups of four or one. Each variant is a separate shared object. Use fruits for pilot, seal choices, then measure building and home. All images are grayscale 320×128 from the OpenCV samples. Independent NumPy reference evaluates literal pixel rectangles and raw AV1 coefficients. One warmup then 15 rotating rounds per holdout image, equal mean of the two medians. Common input preparation and benchmarking excluded. No winner filtering.

The same attempts supply nested budgets for four separate projected reuse scenarios. Charge direct build to both arms. Charge V4 for direct profiling, model choices, every attempted extra build, loading, pilot testing and checking even rejected candidates, and a full Lean invocation covering the four scenarios per compiler and machine. Subgroups allocate Lean time proportionally by graph count. Cached ratios omit common build from both. Offline draw, installation, process startup, score audit and holdout measurement are outside those charges. No extrapolation of cache or frequency effects. Report baseline time divided by V4 time. A value below one loses.

## Replay

Run from this directory on Linux with Lean 4.28, Python with NumPy and Pillow, Node, curl and the chosen compiler. Keep the sibling V3 directory. Use a separate working directory for each simultaneous job.

```bash
set -eo pipefail
mkdir -p obj
python3 draw.py ce2f6e369c1afbd4
for cc in g++ clang++; do
  python3 trial.py "$cc"
  node score.mjs "$cc"
done
```

The draw is reproducible with matching dependencies. Live pilot choices can vary. The plans, Lean instances, raw holdout samples and Node outputs in the Actions artifacts preserve the actual decisions. Recompute the original scores using only the corresponding .plans and .json with score.mjs.
