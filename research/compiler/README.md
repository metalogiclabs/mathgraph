# MathGraph Compiler — finite Boolean specialization

Use this prototype for a deterministic, side-effect-free predicate of one bounded unsigned key. Bind all other inputs before enumerating. The compiler accepts the complete decision table, never infers missing entries, and makes no prediction beyond the declared domain. Changing the context, input encoding, output or upstream version requires rebuilding. Do not use a table when executing the original action has observable side effects.

## Compile an independent example

From this directory with Python 3 and Lean 4.28.0:

```sh
python3 -c 'open("example.raw","wb").write(bytes(int((x % 8) < 3) for x in range(1024)))'
python3 compile.py example.raw example
lean mg_example.lean
```

The input is a raw file with one byte (0 or 1) per unsigned key in increasing order. Its size must be a power of two up to 4096. Include mg_example.h in C99 or C++, call mg_example(x), and fall back to the original function for -1. Validate the source digest in mg_example.json against your reference enumeration. A valid compilation requires a successful Lean check and a separate native replay. The general frontend is compile.py. The qualification driver mgc.py takes simple names in a trusted workspace and assumes 1024 values per workload.

## What is optimized

The compiler searches for pairs of inputs that differ on one bit and give different answers. Their positions are essential, and unneeded coordinates can be zeroed one at a time on the full cube. It compares projected and direct addressing, removes common low zeros, and computes a shortest finite period with a prefix function. It scores payload bytes plus a fixed 32-unit penalty for a non-power-of-two size. The score is a heuristic. It neither predicts CPU cycles nor proves minimum storage. A finite period only holds within the enumerated domain.

## Reproduce

Use the commands in .github/workflows/observation-qualification.yml from the branch root on Ubuntu. The workflow fetches pinned licensed source excerpts at build time. For a specific timing stream, supply the seed printed in the log to python3 bench.py after the optimized build. No timing data is used by synthesis. Logs contain workload, method (0 original, 1 flat, 2 generated), round, nanoseconds, repetitions and sum.

The kernel input is a pair of 5-bit offsets of one universe parameter. It asks Lean.Kernel.isDefEqGuarded about equality of Sort(max u v) and Sort v in an empty environment. L4YAML checks indicator membership. OpenSysML compares rounded binary64 conversions of two consecutive numerators starting at 2^54+x over 16. Basilisk tests C[0][0] >= 0.6 for 32 yaw and pitch bins each, roll fixed. ArduPilot tests whether integer wrap_180(x-512) is positive. Controls are the extracted PKC interval comparisons for [128,767] and coprimality with 210.

## Verification and cost boundary

Equiv.lean checks reference bits against generated bits at every legal index. Bridge.lean independently relates the extracted Lean YAML and PKC wrappers to their reference bits. The other captures, language backends and machine code remain outside the kernel proof. Python checks separate mathematical specifications, exhaustive generated results and timed sums. C99 header tests include two out-of-range inputs per function.

The benchmark times native-language predicates and specialized in-domain lookups, not the guarded C frontend or full applications. It includes dispatch, indexing and summation, excludes builds and external decoding, and measures elapsed time on shared runners. Eleven retained rounds after warm-up rotate the three methods. A uniform stream and a 90% hot subset stream each contain 32,768 keys. Tables fit in cache. Compare against the flat baseline before attributing a speed gain to the compression algorithm. No energy, hardware counter or whole-application improvement is established.
