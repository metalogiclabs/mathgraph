# When does the receiver need a ruling?

[Protocol](https://github.com/metalogiclabs/mathgraph/blob/f3f0f1af12822186de85c35efb90722901272141/qualification/inquiry/README.md) · [Sealed discovery](https://github.com/metalogiclabs/mathgraph/actions/runs/52379579282) · [Native replay and table certificates](https://github.com/metalogiclabs/mathgraph/actions/runs/52379846002) · [General proofs](https://github.com/metalogiclabs/mathgraph/actions/runs/52379959296)

MathGraph searches a supplied space of formal interpretations. It treats a question as consequential when two surviving interpretations answer it differently and disagree on what the receiver needs. A question is indispensable within a sufficient menu if dropping it leaves such a pair agreeing on every remaining question. The search merges tests that induce the same split, including complements.

## PKC and NAIF

**Does the consumer require a particular signed component tuple at a half-turn, or is either representative acceptable? If a particular one is required, what tie-breaking rule warrants it?**

The [NAIF matrix-to-quaternion convention](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/rotation.html) fixes a nonnegative scalar and identifies a uniqueness exception at π. A rotation-only reader needs zero extra answers. A signed reader can ask the following nine independent binary questions. For each axis below, the matrix is 2uuᵀ/(uᵀu) − I. Is the indicated SPICE vector component positive?

| Axis u | Component |
|---|---|
| (1,0,0) | x |
| (0,1,0) | y |
| (0,0,1) | z |
| (1,1,0) | x |
| (1,−1,0) | x |
| (1,0,1) | x |
| (1,0,−1) | x |
| (0,1,1) | y |
| (0,1,−1) | y |

This is the menu for 24 proper signed permutation matrices. Nonnegative scalar reduces 2²⁴ possible sign tables to 2⁹. CSPICE N0067 returned one surviving table. This is no assertion of a mandated sign, nor a claim that one conversion needs nine extra bits. One general convention could settle them all.

## L4YAML

**When checking duplicate cyclic mapping keys, should equality preserve the topology of the cycle, compare only the unfolded values, or use another stated policy?**

[YAML 1.2.2 §3.2.1.3](https://yaml.org/spec/1.2.2/#3213-node-comparison) explicitly delegates this case. For a ring of length n, put n unary sequences around an alias to the outer sequence. Compare lengths (1,2), (1,3), (1,4), (2,3), (2,4) and (3,4). The first generated example is

```yaml
? &a [*a]
: 0
? &b [[*b]]
: 1
```

Every depth has the same arity in both keys. One returns to the root after one step, the other after two. Unfolding equality makes the keys duplicates. Rooted graph isomorphism separates them. Under only the declared equivalence assumptions, 15 partitions survive. If the first pair is equal, five partitions remain and three further comparisons suffice. If unequal, ten remain and five further comparisons suffice. Each of the six pairs is indispensable in a fixed suite since it could be the only merged pair. The parser and LibYAML graph checks validate the examples, without deciding policy.

## Evidence boundary

The generator received the domain language, constraints and receiver observations. No native outputs were used for selection. The two search spaces were independently reconstructed by different algorithms, with all 512 and 64 subsets checked respectively. This was a controlled replay with known domains, not an externally blinded study. Lean verified the general theorems and minima on encoded tables. Source interpretation, extraction, native adapters and completeness beyond these fragments remain outside the kernel.

[Engine](../../mathgraph_check/inquiry.py) · [Generator](find.py) · [Independent verifier](verify.py) · [Inquiry.lean](Inquiry.lean) · [Authority.lean](Authority.lean)
