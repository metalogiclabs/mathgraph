# V5 · When to profile

[Trial source](https://github.com/metalogiclabs/mathgraph/tree/df831e212dc9e661317dfb61fe1c1566841b8bae/research/compiler-v5) · [proof and mutation test](https://github.com/metalogiclabs/mathgraph/actions/runs/52486576695) · [qualification](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252)

## What is reused

[Stop.lean](../observation-induction/Stop.lean) already prices inquiry and proves the adaptive stop-or-buy recurrence. [V4](../compiler-v4/README.md) already supplies the native schedules, profiling loop, 3% switching margin and independent numerical references. V5 compiles a pre-profiling policy over those existing alternatives. Earlier future-equivalence work identified indistinguishable states of complete machines. Here the remaining computation is an acyclic question policy with paid intermediate observations. No private archives are needed to build it.

Established precedents include [ordered graph reduction](https://ieee-ceda.org/media/graph-based-algorithms-boolean-function-manipulation), [cost-sensitive diagnostic policies](https://ocs.aaai.org/Library/JAIR/Vol24/jair24-008.php) and [cost-benefit based adaptive compilation](https://www.cs.virginia.edu/~soffa/cs851/arnold.pdf). No priority claim. Our specific integration connects the observed cost of a compiler search to a proof of which question histories can share execution and a checkable gate deployed ahead of the pilot.

## Scope of optimality

The field order is high reuse bit, Arm, Clang, Haar, low reuse bit. Reuse codes 00, 01, 10, 11 represent 1M, 100M, 1B and 10B positions per graph. At each prefix choose direct, full search or pay to inspect the next field. Full search tries both alternatives and keeps V4's penalized pilot winner. The two terminal actions are binding. No changes to field order, extra schedules or perfect knowledge of holdout latency are allowed.

Each field costs 1,000 model nanoseconds per case. We reconstruct 64 aggregate rows from both [V4 archives](../compiler-v4/RESULTS.md). Subtract the 1M direct total from 10B to estimate runtime without common build. The 10B full runtime ratio and incremental setup estimate apply to every horizon. These rounded measurements and this supplied tariff define the training objective. Each archived subgroup contributes all its jobs at each horizon. The cold test instead charges actual gate execution and proof build.

[Gate.lean](Gate.lean) reduces each stop to the cheaper terminal option and invokes Inquiry.optimal for the lower bound. [Fit.lean](Fit.lean) proves legality and attainment for the generated menu and gate. Lean also proves equality of gates iff all finite Boolean answer suffixes yield the same next field or terminal action. Equal encodings under a correct decoder imply equal gates. Hence merging structurally equal residuals suffices, and different residuals require different encodings. We protect paid field identity as well as final decisions. This is a minimum representation for the fixed observable policy. It says nothing about minimum machine instructions or all possible optimizers.

The frozen 11-occurrence tree has seven distinct residuals after sharing the terminal states. Lean checks distinctness. Original proof development failures [1](https://github.com/metalogiclabs/mathgraph/actions/runs/52486332196) and [2](https://github.com/metalogiclabs/mathgraph/actions/runs/52486470055) preceded the successful proof. Substituting unconditional bypass failed its cost certificate. The ledger parser, Python and C++ execution, compiler, raw observations and hardware forecasts sit outside Lean.

## Independent checks and accounting

Two precommitted cohorts use seed 440620f14e220f55 and cohort indices 0 and 1. Each has 25 AV1 shapes excluding earlier draws and 75 blocks of 16 upright features from three different shipped OpenCV models. Blocks may overlap. The cohorts use different model files and holdout images, with fruits as pilot. Production-derived kernels and synthetic reuse scenarios do not establish application throughput.

The primary mixed scenario shuffles 25 of each reuse level per cohort. Direct specialization uses the same fully unrolled arithmetic. Search includes building and checking both alternatives even when they lose. Deployment choices are sealed before running skipped searches for the full-search control, then all choices are sealed before two holdout images. V4's NumPy oracle checks every measured result. Node solves the logged training table bottom up, checks all routes, seal consistency and pilot choices, then scores the holdout using equal means of two medians of 15 rotating rounds. Native functions run on 256 positions repeated 64 times per timing. Same operator, separate jobs. Pilot samples and holdout samples are shared across paired comparisons.

Cold V5 pays one full fit, proof compilation and check per cohort, gate load and dispatch, common direct build, all funded searches and projected execution. Warm excludes fit and proof. Direct pays build and execution. Full pays build, all searches and execution. Unrelated offline research, dependencies, draw and scoring are excluded. The single pilot image load belongs to the first search. Uniform diagnostics replay the same search prices. No charge for skipped counterfactuals in primary V5. A ratio above one favors V5. CI host variability limits precision, especially small differences.

## Replay

Use the pinned workflow with the original seed or the following from this directory with Lean 4.28.0, Python with NumPy and Pillow, Node, curl and a native compiler. Run each cohort and compiler in a separate checkout.

```bash
set -eo pipefail
export LEAN_PATH=.
start=$(date +%s%N)
cp ../observation-induction/Stop.lean .
lean -o Stop.olean Stop.lean
lean -o Gate.olean Gate.lean
python3 fit.py
lean Fit.lean
echo $(($(date +%s%N)-start)) > setup.ns
mkdir -p obj
python3 draw.py 440620f14e220f55 0
python3 trial.py g++
node audit.mjs
```

For exact rescoring, use the per-job artifact JSON and setup.ns with audit.mjs. Live recompilation can change timings and pilot winners.
