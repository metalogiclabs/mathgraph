# MathGraph Compiler V6

[Historical receipts](https://github.com/metalogiclabs/mathgraph/actions/runs/52489214183) · [Lean proof and negative control](https://github.com/metalogiclabs/mathgraph/actions/runs/52489509490) · [Trial commit](https://github.com/metalogiclabs/mathgraph/tree/9536cb6b7c04aa08ad133309d7479c41a0226915/research/compiler-v6) · [Blind qualification](https://github.com/metalogiclabs/mathgraph/actions/runs/52489807986)

## What must survive

Preserve the cheaper aggregate action in every one of 32 historical contexts. We chose exact preservation with no tolerance or uncertainty band. Each context fixes two reuse bits (00, 01, 10, 11 for 1M, 100M, 1B, 10B), architecture, compiler and workload family. The two actions are direct specialization and profiling both additional V4 schedules with the 3% switching penalty. This protects final actions. V5 protected the sequence of paid checks as well. They solve different minimization problems.

[archive.py](archive.py) sums the two V5 cohorts from [run 52486777252](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252). For each graph, combine the medians on the two holdouts and project to the declared position count. Add the recorded cost of trying all schedules to full search. The common direct build cancels. Store integer pairs in 1/32768 ns, ordered by high bit, Arm, Clang, Haar, low bit. The training criterion excludes gate dispatch and proof effort. No holdout timing enters policy synthesis.

[discover.py](discover.py) explores informative binary field tests in any order for each nonconstant subproblem. It retains nondominated test count, depth and total visits. [Min.lean](Min.lean) independently lower bounds every exact binary tree using the five fields, including repeated tests, by truncating the recurrence and charging zero for unexplored subtrees. [Fit.lean](Fit.lean) computes the labels from the integer pairs and checks coverage, both lower bounds and attainment. A deliberately substituted high-bit rule fails. Neither a custom Boolean predicate counted as a single test nor a different cost model is covered. The archive parser, generation of native code, hardware timings and predictions are outside Lean.

## Frozen policy

- Below one billion positions choose direct.
- At either high reuse level on Arm choose full.
- On x86 GCC at high reuse choose full for AV1 and direct for Haar.
- On x86 Clang choose full only at ten billion.

This tree needs five test nodes, a maximum of four questions and an average of two over equally weighted contexts. The prior one-question rule funds all high reuse. It disagrees with four historical labels. The hash of policy.json was fixed before the draw as d7c1a941cb8d9479d301ab9ab19b3b5006c7b36e6cf0a08577bc0db9a9fbdef2.

## Prospective test

Seed fe79acd768e493b4. Two cohorts each have 25 fresh libaom resizer shapes excluding V3 through V5, and 75 blocks of 16 upright feature responses from two new OpenCV cascade files. Blocks may overlap. Fruits remains the pilot. Apple and stuff, then orange and starry_night supply the two holdouts per cohort. File identity is checked by Git blob ID. These are production-derived kernels and repeated image batches, not end-to-end applications or measured customer traffic.

Each worker shuffles 25 of each reuse level for the primary mixed scenario. Execution uses the unchanged V4 direct implementation, generator, NumPy references and native timing loop. V6 seals its actual choices before generating skipped alternatives for controls. Choices and counterfactuals are sealed before holdout. Both policies use identical trial prices including common compilation, one pilot image load if needed, attempted search, measured decision overhead and projected runtime from 15 rotating rounds of 16,384 positions per holdout. V6 also pays JSON loading and trace creation. Cold V6 additionally pays the full search for the tree and Lean checks once per worker. Warm V6 assumes an already verified policy. Prior V5 data collection, dependency installation and offline audit are excluded.

Separately each worker executes one billion positions per method on its first shuffled Haar graph using alternating chunks on both images. This counts actual work with reused inputs. If the selected implementation is direct, the two timings are averaged to avoid inventing an execution difference between identical implementations. For this standalone stress comparison the cold price again includes a whole proof build. Do not add this to the mixed comparison.

Node solves a separate bottom-up problem over all 243 partial assignments, verifies all 32 routes, checks decisions and counts and scores the paired control. Python replay independently checks the mixed and counted prices. One operator, separate workers. Tiny differences are sensitive to CI noise.

## Replay

Run from this directory on Linux with Lean 4.28, Python with NumPy and Pillow, Node, curl and GCC or Clang. Retain the sibling V3 and V4 directories. Change 0 to 1 for the second cohort. Use separate checkouts for concurrent jobs.

```bash
set -eo pipefail
export LEAN_PATH=.
start=$(date +%s%N)
python3 discover.py
lean -o Min.olean Min.lean
lean Fit.lean
echo $(($(date +%s%N)-start)) > setup.ns
mkdir -p obj
python3 draw.py fe79acd768e493b4 0
python3 trial.py g++
node score.mjs
```

For exact rescoring put the eight unzipped v6-* folders under receipts and run python3 replay.py. Running the compiler again can change timings and schedule selections.
