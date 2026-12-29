# V3 qualification, 29 December 2026

[Run 52479593003](https://github.com/metalogiclabs/mathgraph/actions/runs/52479593003) used [the frozen sources](https://github.com/metalogiclabs/mathgraph/tree/977d6d6b669243611ce41e9d78260e084fc6f587/research/compiler-v3). See README for scope and cost accounting. No redraws, exclusions or retuning.

100/100 graphs changed. The search scored 1,553,042 proposals and kept 1,468 definitions including 129 using earlier definitions. The arithmetic score fell from 22,237 to 20,287. For example, graph 0 synthesizes t = 4 x[10] − x[11] and reuses it across outputs. The first output also rewrites −8 x[2] + 3 x[3] as −x[3] − 4 (2 x[2] − x[3]). These are instances of known algebra. The program chose the factors.

Each native check compares 409,600 rows or 7,983,104 output bytes. The local GCC 14.2.0 replay on EPYC 9V74 used the same source via GitHub with a terminal newline added, copied local header constants, identical graph digest and identical verification trace. [Local medians](local-medians.csv) are nanoseconds per 16,384 rows. Local aggregate steady-state ratios were 3.47815 vs upstream and 1.01273 vs direct, winning 100 and 63 graphs respectively. Local replay provides no Lean or net cost measurement.

Local reproducibility hashes, SHA-256

```
6563fd3924c10f5ed3853ee5aee806e1e5f51baf2c9ff8ced0a44edf29725312  graphs.json
356257dd3a28440980170ec28e5a0311e14856fc71b8826eade3efa46ab865f7  Proof.lean
7d32c55bcc3a359c6b2fd3596c01b1fb543f677699b5b46a4f6424ef81250d5d  compiled.h
b95e481baca34c412122027cecfd96f6a0cad18861300b407976697360d8c3db  plans.json
93bfa263894c12df03b4c437710ec6d51612485f181f6f1116b8b29f8f9e3e2e  checks.bin
```

## Decision

Lean checked 1,949 output identities on each architecture. The workflow printed axioms for the first identity only. A new replay workflow adds a negative control for future runs. It was not part of these results.

At one million rows per graph all four configurations lost under the frozen cost rule. At one billion they all beat the upstream C kernel but all lost to direct specialization. Arithmetic reduction alone failed to predict profitable synthesis. The Clang Arm aggregate regressed even before costs. Do not enable unconditional synthesis. A future trial should freeze an abstention rule and measure marginal compilation separately on fresh independent applications.

Artifact identifiers and digests

- [v3-ubuntu-latest](https://github.com/metalogiclabs/mathgraph/actions/runs/52479593003/artifacts/18128100518) sha256:83823ea5ab8fb29713971437a21d44d46337876e4106a10f6171e0796a169bfc
- [v3-ubuntu-24.04-arm](https://github.com/metalogiclabs/mathgraph/actions/runs/52479593003/artifacts/18127800654) sha256:37dfd175b25068deb6dc35b3342e4cfc00514216d26387939febc71194e5a042

Selected lines from job logs follow. Timing and synthesis are in nanoseconds. Net projections are for one million and one billion rows per graph respectively.

## [Job 162350660522](https://github.com/metalogiclabs/mathgraph/actions/runs/52479593003/job/162350660522)

```
draw 43d75d6501d0b843
seed 43d75d6501d0b843 pool 283 outputs 1949 source eb3878950e73370e15ad98ddd4d5884b8febdcf09c2ad2fb02acc70b045fec99
24cf80ec6958a364c1bdb26ff096260eddcdaeb519da3b0c58ee9f1e347627e1  mgc3.py
aa0a7b4d2d306a7a42cfc8712aa9cbb36c7ff2af14e250d7439b17fc013abfb7  bench.cpp
a00dde2bfd72ad5a4e5b738eaff9346ee3a8ca301c55325c175cb8f7cf309d8c  audit.mjs
6563fd3924c10f5ed3853ee5aee806e1e5f51baf2c9ff8ced0a44edf29725312  graphs.json
Model name:                              AMD EPYC 7763 64-Core Processor
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
synthesis_ns 24691411826
summary 100 changed 100 tried 1553042 invented 1468 scores 22237 20287
'proof_0_0' depends on axioms: [propext, Quot.sound]
timing 182240468868
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
verified 100 7983104 93bfa263894c12df03b4c437710ec6d51612485f181f6f1116b8b29f8f9e3e2e
stats g++ charge_s 201.384535236
stats g++ (128,) vs native wins 100 geo 2.91623 total 2.98418 ns 8190.99 2744.81 break_even 36977177 net_1M_1B 0.04013 2.7802
stats g++ (128,) vs direct wins 78 geo 1.05069 total 1.05352 ns 2891.72 2744.81 break_even 1370798925 net_1M_1B 0.01417 0.98151
stats g++ (4096,) vs native wins 100 geo 2.92736 total 3.00014 ns 8194.57 2731.4 break_even 36862230 net_1M_1B 0.04015 2.79413
stats g++ (4096,) vs direct wins 83 geo 1.05119 total 1.05545 ns 2882.84 2731.4 break_even 1329741755 net_1M_1B 0.01412 0.98297
stats g++ (128, 4096) vs native wins 100 geo 2.92173 total 2.99214 ns 8192.78 2738.1 break_even 36919614 net_1M_1B 0.04014 2.78715
stats g++ (128, 4096) vs direct wins 80 geo 1.05093 total 1.05448 ns 2887.28 2738.1 break_even 1349958237 net_1M_1B 0.01414 0.98224
Ubuntu clang version 21.1.8 (6ubuntu1)
verified 100 7983104 93bfa263894c12df03b4c437710ec6d51612485f181f6f1116b8b29f8f9e3e2e
stats clang++ charge_s 317.500850141
stats clang++ (128,) vs native wins 100 geo 3.07166 total 2.87159 ns 4786.03 1666.68 break_even 101784442 net_1M_1B 0.015 2.41209
stats clang++ (128,) vs direct wins 67 geo 1.00899 total 1.0119 ns 1686.51 1666.68 break_even 16011320501 net_1M_1B 0.00528 0.84998
stats clang++ (4096,) vs native wins 100 geo 3.15488 total 2.94604 ns 4783.63 1623.75 break_even 100478720 net_1M_1B 0.01499 2.4642
stats clang++ (4096,) vs direct wins 65 geo 1.00899 total 1.01121 ns 1641.94 1623.75 break_even 17450210512 net_1M_1B 0.00515 0.84582
stats clang++ (128, 4096) vs native wins 100 geo 3.11233 total 2.90833 ns 4784.83 1645.22 break_even 101127366 net_1M_1B 0.01499 2.43786
stats clang++ (128, 4096) vs direct wins 69 geo 1.00901 total 1.01156 ns 1664.23 1645.22 break_even 16699828421 net_1M_1B 0.00521 0.84792
```

## [Job 162350660588](https://github.com/metalogiclabs/mathgraph/actions/runs/52479593003/job/162350660588)

```
draw 43d75d6501d0b843
seed 43d75d6501d0b843 pool 283 outputs 1949 source eb3878950e73370e15ad98ddd4d5884b8febdcf09c2ad2fb02acc70b045fec99
24cf80ec6958a364c1bdb26ff096260eddcdaeb519da3b0c58ee9f1e347627e1  mgc3.py
aa0a7b4d2d306a7a42cfc8712aa9cbb36c7ff2af14e250d7439b17fc013abfb7  bench.cpp
a00dde2bfd72ad5a4e5b738eaff9346ee3a8ca301c55325c175cb8f7cf309d8c  audit.mjs
6563fd3924c10f5ed3853ee5aee806e1e5f51baf2c9ff8ced0a44edf29725312  graphs.json
Model name:                              Neoverse-V3
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
synthesis_ns 17654902106
summary 100 changed 100 tried 1553042 invented 1468 scores 22237 20287
'proof_0_0' depends on axioms: [propext, Quot.sound]
timing 112890800889
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
verified 100 7983104 93bfa263894c12df03b4c437710ec6d51612485f181f6f1116b8b29f8f9e3e2e
stats g++ charge_s 130.567099877
stats g++ (128,) vs native wins 100 geo 4.96612 total 4.86004 ns 6960.04 1432.1 break_even 23619475 net_1M_1B 0.05273 4.45396
stats g++ (128,) vs direct wins 60 geo 0.99004 total 1.00284 ns 1436.17 1432.1 break_even 32060838601 net_1M_1B 0.01088 0.91905
stats g++ (4096,) vs native wins 100 geo 4.966 total 4.85878 ns 6957.02 1431.84 break_even 23631319 net_1M_1B 0.05271 4.45275
stats g++ (4096,) vs direct wins 58 geo 0.98905 total 1.00197 ns 1434.67 1431.84 break_even 46207760245 net_1M_1B 0.01087 0.91824
stats g++ (128, 4096) vs native wins 100 geo 4.96605 total 4.85941 ns 6958.53 1431.97 break_even 23625395 net_1M_1B 0.05272 4.45335
stats g++ (128, 4096) vs direct wins 60 geo 0.98955 total 1.00241 ns 1435.42 1431.97 break_even 37855782911 net_1M_1B 0.01087 0.91865
Ubuntu clang version 18.1.3 (1ubuntu1)
verified 100 7983104 93bfa263894c12df03b4c437710ec6d51612485f181f6f1116b8b29f8f9e3e2e
stats clang++ charge_s 132.608680862
stats clang++ (128,) vs native wins 100 geo 1.66319 total 1.59761 ns 3765.3 2356.83 break_even 94150996 net_1M_1B 0.0279 1.51251
stats clang++ (128,) vs direct wins 27 geo 0.9824 total 0.98323 ns 2317.32 2356.83 break_even never net_1M_1B 0.01717 0.93086
stats clang++ (4096,) vs native wins 100 geo 1.66172 total 1.59582 ns 3761.62 2357.17 break_even 94420690 net_1M_1B 0.02787 1.51082
stats clang++ (4096,) vs direct wins 23 geo 0.9816 total 0.98244 ns 2315.79 2357.17 break_even never net_1M_1B 0.01716 0.93012
stats clang++ (128, 4096) vs native wins 100 geo 1.66245 total 1.59671 ns 3763.46 2357.0 break_even 94285651 net_1M_1B 0.02788 1.51167
stats clang++ (128, 4096) vs direct wins 26 geo 0.982 total 0.98284 ns 2316.56 2357.0 break_even never net_1M_1B 0.01716 0.93049
```
