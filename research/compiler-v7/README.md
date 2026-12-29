# V7 · Reuse of previously established feature responses

[Trial sources](https://github.com/metalogiclabs/mathgraph/tree/09efef92dd1b2f99c439ea61e4fa99c8f48560e2/research/compiler-v7) · [Proof](Reuse.lean) · [V6 checkpoint](../compiler-v6/RESULTS.md)

## Contract and evidence

V6 identified the cost of reverifying a policy. V7 asks a different question within its low-reuse direct branch. Given a stream of revisions, which previously compiled feature responses can satisfy current requests? The protected result is an ordered vector of 16 signed integer Haar responses on 256 consecutive horizontal windows. Each request expands its rectangle description to sorted nonzero integral-image corners with fixed stride 321. Missing rows are grouped into a single native module. A changed output order only changes the call list. Raw image values and results are never cached.

The semantic cache checks a new corner vector against the entire 65 by 65 pixel coefficient table using cumulative sums. Integer bounds are checked at every request. The native cache additionally checks the in-process compiler and target contract and optimization level. The compiler executable, processor, ABI, generator and other flags are fixed for the lifetime of the worker. Moving from -O3 to -O2 forces new native code but preserves mathematical knowledge. Neither serialized code nor authority to skip unrelated proofs crosses a process boundary. A long-lived cache with untrusted storage would need its own validation.

[Reuse.lean](Reuse.lean) establishes that for fixed widths, testing every binary vector already distinguishes every two different integer linear forms. It also proves the minimum number of new distinct keys needed under an append-only, initially known cache when a purchase installs one fact. This holds for any order, even with duplicate requests. Compatibility includes equality of the specified native context by definition. No lower bound is claimed on wall time, proof size, modules, or on a representation permitted to combine cached features to synthesize other ones. The theorem concerns mathematical coefficients and abstract keys. The C++ generator, emitted object files, integral-image transform and machine arithmetic are outside the Lean kernel. The Node verifier independently uses dense pixel identities and recomputes output digests for the finite run.

## Blind protocol

Two panels from seed e377fbc3a26b1c75. Each uses four shipped [OpenCV 4.11.0 Haar models](https://github.com/opencv/opencv/tree/4.11.0/data/haarcascades) and four sample images. These source families and images were known. The block offsets, order, replacements and permutations were drawn after freezing the implementation. Only upright features are used. The request histories are constructed, not recorded deployment traces.

For each of eight selected blocks in a panel, process 11 requests in order. Start fresh, repeat, shift twice, replace one row, permute, split rectangles without changing values, change a coefficient, revert, switch compilation level and restore. Caches persist across all eight blocks of a panel. No future requests are inspected by the compiler. Results are compared to NumPy pixel-window sums on every request.

- Whole caches the entire normalized ordered graph with its native settings, compiling a single fully specialized loop per miss.
- Raw caches separate native rows by their literal rectangle lists and uses the same code generator and dispatch mechanism as V7.
- V7 separates mathematical and native reuse and recognizes changes of representation.
- Generic is an unspecialized C++ loop over the normalized coefficients. It avoids all per-request builds and is a separate control for the value of specialization.

All workers run all four methods. Preparation order rotates by stream and step. Execution order rotates over four images. Each image supplies 1,024 batches of 256 positions, cycling 32 vertical offsets. The host loop forces output materialization. One method executes 1,048,576 positions per request, with repeated inputs. No runtime projections. Total time sums measured per-request preparation and invocation plus one host build per method. Cold V7 also charges the Lean invocation once per worker. Reference generation, comparison, input conversion, process and dependency setup, archival and offline audit are excluded. Warm means an existing checked theorem, with empty native caches at the start of each panel. The host and generic fallback are built once at -O3. Optimization-level requests apply to generated native specializations.

## Replay and lineage

The [first proof](https://github.com/metalogiclabs/mathgraph/actions/runs/52497127326) passed. The [first draw](https://github.com/metalogiclabs/mathgraph/actions/runs/52497663088) exposed a missing Python image import before measurement. Fixed that import and pinned the original seed. [Native collection](https://github.com/metalogiclabs/mathgraph/actions/runs/52497872638) completed all timed work and sealed each trace, then failed in the independent Node image digest check. The checker omitted the integral-image left padding column. A separate local smoke case reproduced that offset. [Corrected checker](https://github.com/metalogiclabs/mathgraph/commit/4bbf77662ffe6ac57ea270661211d15ac55eee2d) changes one index. [Audit workflow](https://github.com/metalogiclabs/mathgraph/actions/runs/52498161675) uses the archived files without rerunning any timings. Eight trace hashes, two source manifests and four image hashes per panel are pinned.

From this directory on Linux with Lean 4.28, Python with NumPy and Pillow, curl, Node, GCC and Clang, use an isolated checkout per configuration.

```bash
set -eo pipefail
start=$(date +%s%N)
lean Reuse.lean | tee proof.log
echo $(($(date +%s%N)-start)) > proof.ns
python3 draw.py e377fbc3a26b1c75 0
python3 trial.py g++
node audit.mjs
```

Change 0 to 1 and g++ to clang++ as appropriate. Recompiling measures a new lifetime. For original scores, put the original eight unzipped v7-* directories under receipts and follow the [audit workflow](../../.github/workflows/compiler-v7.yml). Independent implementations and workers were operated by one operator. No external human replication.
