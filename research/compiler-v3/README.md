# MathGraph Compiler V3

[First draw and qualification](https://github.com/metalogiclabs/mathgraph/actions/runs/52479593003) at 977d6d6b669243611ce41e9d78260e084fc6f587. Search frozen at b533605e37e94921dd1ab29f90f4333e41aa2180. Seed 43d75d6501d0b843. Use the same seed on any repair. Keep every loss.

## Boundary

The workload is one public production algorithm, the [libaom AV1 row interpolator](https://github.com/arthenica/libaom/blob/402e264b94fd74bdf66837da216b6251805b4ae4/av1/common/resize.c). We knew the family and wrote the extractor. Sample 100 distinct small fixed-size downsampling graphs without replacement from 283 possible shapes, widths 8–36 and outputs strictly between ceil(width/2) and width. The draw occurred after fixing code and scoring. These are production-derived specializations. No deployment traces, unrelated applications or full codec throughput measurements. The native reference uses extracted functions, tables and local equivalents of supporting macros. The upscale bank is unreachable.

The search language is supplied. V3 proposes two-term integer linear forms using observed coefficient ratios and unit directions, derives residual terms and reuses previous inventions recursively. It greedily accepts reductions in an arithmetic count through at most 48 rounds. No latency feedback, learned thresholds, exhaustive graph enumeration, guaranteed optimality or claim of historical priority. The direct control merges duplicate inputs and unrolls the same fixed graph without synthesis.

Lean checks each output over arbitrary integer inputs under any common postprocessing function. Range checks, independent Node basis expansion and native differential tests cover separate boundaries. The extractor, proof printer, C++ lowering, backend and machine are outside the Lean theorem. Both jobs and the separate checker have the same operator.

## Replay

Use the pinned workflow from the first draw with the seed supplied explicitly instead of rerunning its random draw. In this directory on Linux with Lean 4.28.0, Python 3, curl, Node and both compilers installed, run

```bash
set -eo pipefail
seed=43d75d6501d0b843
python3 extract.py "$seed"
start=$(date +%s%N)
python3 mgc3.py graphs.json
lean Proof.lean | tee proof.log
echo $(($(date +%s%N)-start)) > proof.ns
for c in g++ clang++; do
  start=$(date +%s%N)
  "$c" -O3 -march=native -std=c++17 -DNDEBUG bench.cpp -o runner
  echo $(($(date +%s%N)-start)) > "$c.ns"
  ./runner "$seed" > "$c.log"
  node audit.mjs
  python3 score.py "$c"
done
```

Each method sees the same bytes, with a shuffled graph order, rotating method order and 12 measured rounds after warmup. Use the median for each method and batch size, then equal weighting of 128 and 4096 row batches. Equal row counts across graphs. The aggregate ratio divides summed baseline time by summed V3 time. Geometric mean ratios and win counts give complementary views. No outliers removed.

Net ratios are projections using measured times. Charge V3 for synthesis, proof generation, Lean and the entire combined native build, giving the baseline free compilation. Exclude common extraction, installation, validation and benchmarking. Break-even is rows per graph, assuming repeated use of all 100. No allowance for production code-cache pressure, memory cost, dispatch or changing shapes. Shared CI timings do not measure deployment variability.
