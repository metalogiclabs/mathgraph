# V4 qualification · 29 December 2026

See [protocol](README.md) and [Lean policy](Policy.lean). Each ratio divides direct-specialization time by V4 time including common direct compilation, measured extra effort and projected deployment time. Ratios above 1 favor V4. The pilot is a separate image. Reuse is per kernel. No deployment counts were measured.

The [initial proof build](https://github.com/metalogiclabs/mathgraph/actions/runs/52482038978) rejected an unavailable tactic. The [replacement proof passed](https://github.com/metalogiclabs/mathgraph/actions/runs/52482139755) before the first draw.

The second draw was commissioned after examining the first, to test transfer. It excluded the 25 first-draw AV1 shapes and replaced the detector models with profile face, full body and upper body. Pilot remained fruits. Held-out images became HappyFish and baboon, occupying the building and home slots respectively. Use `python3 replication.py 6d23167f68f20bbd` in place of draw.py for replication. Git diff guarded the policy, generator, trial, scorer and V3 dependencies against retuning. The second run used fresh hosted workers under the same operator. These two draws share workload families.

## Results

| Draw | Backend | 1M | 100M | 1B | 10B |
|---|---|---:|---:|---:|---:|
| 1 | x86 GCC | 0.86933 | 0.97666 | 1.03945 | 1.06011 |
| 1 | x86 Clang | 0.88164 | 0.95661 | 0.95716 | 0.99281 |
| 1 | Arm GCC | 0.87163 | 0.97555 | 1.13289 | 1.15976 |
| 1 | Arm Clang | 0.84671 | 1.00632 | 1.08620 | 1.11545 |
| 2 | x86 GCC | 0.84240 | 0.96325 | 1.00365 | 1.02365 |
| 2 | x86 Clang | 0.87771 | 0.96280 | 0.96930 | 0.99520 |
| 2 | Arm GCC | 0.86384 | 0.96917 | 1.06855 | 1.09500 |
| 2 | Arm Clang | 0.83824 | 1.01066 | 1.08487 | 1.11631 |

Across two draws Lean checked 3,200 budget and selection pairs. Both trials passed native comparisons with NumPy. All eight jobs lost at one million positions despite declining every alternative. Profiling and proof are real costs. The 1B estimates favor V4 in six jobs. Treat small changes such as 1.00365 as inconclusive given hosted timing noise. The two compiler jobs can use different CPUs, so comparisons are paired within jobs only.

At 1B the four Arm jobs all explored both variants on every graph. Those gains establish the value of choosing a schedule here. They cannot establish an advantage from varying the search depth. Arm Clang gained across both families in both draws. On x86 GCC, 1B and 10B had the same aggregate picks and runtime ratios to five decimal places, while 1B skipped 55 and 69 second attempts. The recorded extra cost differences were 4.93 and 7.00 seconds. These are nested evaluations sharing pilot data, not independent reruns.

In the second x86 Clang job at 1B, the policy paid 16.02 seconds extra, tried at least one alternative for every kernel and kept direct code for all 100. The largest unresolved issue is estimating whether it pays to collect pilot evidence. Test a separately frozen pre-pilot gate against both direct and full search on fresh applications. Do not promote a universal gain or a latency-optimality claim.

## Evidence

Selected log lines and artifacts below. Budget and pick triples count zero, one and two. Wins and losses compare held-out runtime per graph before charges. Sum costs across the cohort for net ratios. See the protocol for timing and verification boundaries.

## First trial

[Run 52482378172](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172) at [58ada29c0](https://github.com/metalogiclabs/mathgraph/tree/58ada29c0761ff7b3f7ad45accb4e8529c20dffa/research/compiler-v4).

- [v4-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/artifacts/18129165275) sha256:7d05333ef3d2bdecd23040fe2035ae9a55675a63580a0d18388aac8f411d9065
- [v4-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/artifacts/18127864102) sha256:46789b84bdd70f92535b4952fa852a48f3737fc44f30c2a6d7d1acef0a1638c6
- [v4-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/artifacts/18127488504) sha256:65b6159bf3e682253ace13ef7a6488d685792d54d8b78e734627bba0f97bcc02
- [v4-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/artifacts/18126999169) sha256:70334946fad8669e99299821e93df8b2b780a119a7a2e576d2c2336b606b4535

### [Job 162359972743](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/job/162359972743)

```
draw ce2f6e369c1afbd4 b398ee7bdc3b5336559a65c26a05d843c2c5b943e4097c7136f9f3c67bf49454
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
85753be67e4b008c210d9987622f09b6742db6a4c87c9cc8e135c789ebda25cc  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
e0ca12cabef5b29caf34be98c182096b7a2e0a9dac0c67ae471ba96a59f5d474  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Intel(R) Xeon(R) 6975P-C
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
locked g++ 29b669ac335b359b46b31fb3fa9148b14a637f7d63c8581e6ed8ece0d0938d5c
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified g++ 400 1758357803
stats g++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.95379 direct_s 12.99869 net 0.86933 cached 0.26639
stats g++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.53219 direct_s 2.73655 net 0.83719 cached 0.47943
stats g++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.42160 direct_s 10.26214 net 0.87833 cached 0.13365
stats g++ 100000000 all budgets 84/15/1 picks 95/4/1 wins/losses 5 0 run 1.01979 incremental_s 3.36557 direct_s 83.23493 net 0.97666 cached 0.97273
stats g++ 100000000 av1 budgets 9/15/1 picks 20/4/1 wins/losses 5 0 run 1.02890 incremental_s 1.94450 direct_s 51.26065 net 0.98905 cached 0.98855
stats g++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.42107 direct_s 31.97428 net 0.95745 cached 0.93915
stats g++ 1000000000 all budgets 0/55/45 picks 63/25/12 wins/losses 32 5 run 1.06337 incremental_s 14.89141 direct_s 721.74621 net 1.03945 cached 1.04016
stats g++ 1000000000 av1 budgets 0/0/25 picks 14/0/11 wins/losses 11 0 run 1.07599 incremental_s 5.12370 direct_s 492.38883 net 1.06372 cached 1.06403
stats g++ 1000000000 haar budgets 0/55/20 picks 49/25/1 wins/losses 21 5 run 1.03621 incremental_s 9.76771 direct_s 229.35737 net 0.99091 cached 0.99050
stats g++ 10000000000 all budgets 0/0/100 picks 63/25/12 wins/losses 32 5 run 1.06337 incremental_s 19.82100 direct_s 7106.85894 net 1.06011 cached 1.06022
stats g++ 10000000000 av1 budgets 0/0/25 picks 14/0/11 wins/losses 11 0 run 1.07599 incremental_s 5.12369 direct_s 4903.67066 net 1.07475 cached 1.07479
stats g++ 10000000000 haar budgets 0/0/75 picks 49/25/1 wins/losses 21 5 run 1.03621 incremental_s 14.69731 direct_s 2203.18828 net 1.02893 cached 1.02907
```

### [Job 162359972705](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/job/162359972705)

```
draw ce2f6e369c1afbd4 b398ee7bdc3b5336559a65c26a05d843c2c5b943e4097c7136f9f3c67bf49454
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
85753be67e4b008c210d9987622f09b6742db6a4c87c9cc8e135c789ebda25cc  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
e0ca12cabef5b29caf34be98c182096b7a2e0a9dac0c67ae471ba96a59f5d474  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
Ubuntu clang version 21.1.8 (6ubuntu1)
locked clang++ 65bf0d0ba92cb96d4c784f7c44efa02c827dcae06af911fe6f65384efcfb57d7
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified clang++ 400 2297804847
stats clang++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.50030 direct_s 18.62480 net 0.88164 cached 0.21330
stats clang++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.65302 direct_s 8.88338 net 0.93152 cached 0.36654
stats clang++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.84728 direct_s 9.74142 net 0.84060 cached 0.13974
stats clang++ 100000000 all budgets 89/11/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 3.88911 direct_s 85.73929 net 0.95661 cached 0.94574
stats clang++ 100000000 av1 budgets 14/11/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.04230 direct_s 46.29105 net 0.95775 cached 0.94872
stats clang++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.84681 direct_s 39.44824 net 0.95528 cached 0.94202
stats clang++ 1000000000 all budgets 0/20/80 picks 94/2/4 wins/losses 0 6 run 0.99753 incremental_s 29.46953 direct_s 695.87104 net 0.95716 cached 0.95607
stats clang++ 1000000000 av1 budgets 0/0/25 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 10.77053 direct_s 386.36075 net 0.97288 cached 0.97229
stats clang++ 1000000000 haar budgets 0/20/55 picks 69/2/4 wins/losses 0 6 run 0.99444 incremental_s 18.69900 direct_s 309.51029 net 0.93823 cached 0.93641
stats clang++ 10000000000 all budgets 0/0/100 picks 94/2/4 wins/losses 0 6 run 0.99753 incremental_s 32.47576 direct_s 6797.18851 net 0.99281 cached 0.99279
stats clang++ 10000000000 av1 budgets 0/0/25 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 10.77051 direct_s 3787.05777 net 0.99716 cached 0.99716
stats clang++ 10000000000 haar budgets 0/0/75 picks 69/2/4 wins/losses 0 6 run 0.99444 incremental_s 21.70525 direct_s 3010.13074 net 0.98738 cached 0.98734
```

### [Job 162359972672](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/job/162359972672)

```
draw ce2f6e369c1afbd4 b398ee7bdc3b5336559a65c26a05d843c2c5b943e4097c7136f9f3c67bf49454
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
85753be67e4b008c210d9987622f09b6742db6a4c87c9cc8e135c789ebda25cc  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
e0ca12cabef5b29caf34be98c182096b7a2e0a9dac0c67ae471ba96a59f5d474  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Neoverse-N2
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
locked g++ e9fd510288a50837a2a3b2465a0c1c451461a4349e2cb03bf2689337647e005e
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified g++ 400 2221878622
stats g++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.53401 direct_s 17.20533 net 0.87163 cached 0.35592
stats g++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.65705 direct_s 3.43734 net 0.83952 cached 0.44809
stats g++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.87696 direct_s 13.76799 net 0.88003 cached 0.31593
stats g++ 100000000 all budgets 83/15/2 picks 93/7/0 wins/losses 7 0 run 1.00569 incremental_s 4.69856 direct_s 155.83454 net 0.97555 cached 0.97286
stats g++ 100000000 av1 budgets 8/15/2 picks 18/7/0 wins/losses 7 0 run 1.01508 incremental_s 2.82197 direct_s 56.24885 net 0.96518 cached 0.96335
stats g++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.87659 direct_s 99.58570 net 0.98150 cached 0.97881
stats g++ 1000000000 all budgets 0/0/100 picks 18/19/63 wins/losses 82 0 run 1.16286 incremental_s 30.00373 direct_s 1416.10011 net 1.13289 cached 1.13459
stats g++ 1000000000 av1 budgets 0/0/25 picks 18/7/0 wins/losses 7 0 run 1.01508 incremental_s 6.85249 direct_s 536.35345 net 1.00201 cached 1.00202
stats g++ 1000000000 haar budgets 0/0/75 picks 0/12/63 wins/losses 75 0 run 1.27730 incremental_s 23.15124 direct_s 879.74666 net 1.23092 cached 1.23516
stats g++ 10000000000 all budgets 0/0/100 picks 18/19/63 wins/losses 82 0 run 1.16286 incremental_s 30.00370 direct_s 14018.75578 net 1.15976 cached 1.15997
stats g++ 10000000000 av1 budgets 0/0/25 picks 18/7/0 wins/losses 7 0 run 1.01508 incremental_s 6.85248 direct_s 5337.39944 net 1.01375 cached 1.01376
stats g++ 10000000000 haar budgets 0/0/75 picks 0/12/63 wins/losses 75 0 run 1.27730 incremental_s 23.15122 direct_s 8681.35634 net 1.27244 cached 1.27296
```

### [Job 162359972572](https://github.com/metalogiclabs/mathgraph/actions/runs/52482378172/job/162359972572)

```
draw ce2f6e369c1afbd4 b398ee7bdc3b5336559a65c26a05d843c2c5b943e4097c7136f9f3c67bf49454
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
85753be67e4b008c210d9987622f09b6742db6a4c87c9cc8e135c789ebda25cc  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
e0ca12cabef5b29caf34be98c182096b7a2e0a9dac0c67ae471ba96a59f5d474  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Neoverse-N2
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
Ubuntu clang version 18.1.3 (1ubuntu1)
locked clang++ 44e44eb6b4b28a1aad4a4ef8e0142d69229ad876f1553d2f728501de4ff0fcb0
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified clang++ 400 2262793682
stats clang++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.52380 direct_s 13.94082 net 0.84671 cached 0.29692
stats clang++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.67453 direct_s 4.37688 net 0.86647 cached 0.46090
stats clang++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.84927 direct_s 9.56394 net 0.83797 cached 0.20918
stats clang++ 100000000 all budgets 82/16/2 picks 86/14/0 wins/losses 14 0 run 1.05874 incremental_s 5.16293 direct_s 119.45919 net 1.00632 cached 1.00709
stats clang++ 100000000 av1 budgets 7/16/2 picks 11/14/0 wins/losses 14 0 run 1.11426 incremental_s 3.31413 direct_s 61.46845 net 1.04416 cached 1.04721
stats clang++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.84880 direct_s 57.99074 net 0.96910 cached 0.96358
stats clang++ 1000000000 all budgets 0/0/100 picks 18/45/37 wins/losses 82 0 run 1.11884 incremental_s 27.60958 direct_s 1078.71705 net 1.08620 cached 1.08733
stats clang++ 1000000000 av1 budgets 0/0/25 picks 8/17/0 wins/losses 17 0 run 1.12359 incremental_s 6.96429 direct_s 580.48269 net 1.10776 cached 1.10855
stats clang++ 1000000000 haar budgets 0/0/75 picks 10/28/37 wins/losses 65 0 run 1.11330 incremental_s 20.64529 direct_s 498.23436 net 1.06211 cached 1.06333
stats clang++ 10000000000 all budgets 0/0/100 picks 18/45/37 wins/losses 82 0 run 1.11884 incremental_s 27.60954 direct_s 10671.29570 net 1.11545 cached 1.11561
stats clang++ 10000000000 av1 budgets 0/0/25 picks 8/17/0 wins/losses 17 0 run 1.12359 incremental_s 6.96428 direct_s 5770.62515 net 1.12198 cached 1.12207
stats clang++ 10000000000 haar budgets 0/0/75 picks 10/28/37 wins/losses 65 0 run 1.11330 incremental_s 20.64526 direct_s 4900.67055 net 1.10787 cached 1.10809
```

## Replication

[Run 52482692152](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152) at [1cf46c338](https://github.com/metalogiclabs/mathgraph/tree/1cf46c33807238929f10c622dd7722af29e1d4b0/research/compiler-v4).

- [v4-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/artifacts/18128861615) sha256:5eff56230f484f829d0ec99e69e325e6322c99bc4c92380ac487a0bde886903a
- [v4-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/artifacts/18128446588) sha256:df9af63167b865bd104e1ba86d6e34dffdfb190d18523eb5e09dd7c7e2899dd8
- [v4-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/artifacts/18127984403) sha256:ebca2f45891fb7dfbdb2daec6e340de79fa1a94ca5cd327e5263b7e7d95bdad4
- [v4-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/artifacts/18127739977) sha256:6691a79081109bb4857069c60d6561ee29240ab55c2a82c6f9dfdd7297c528a5

### [Job 162361062925](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/job/162361062925)

```
draw 6d23167f68f20bbd a5e500a0d4fa7b675581960bfb1cb035d6d84620e3f851fc8544ec0eaf51d7fa
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
268136614bc109552e1772df21639c4615509b0e75b6bc17e8d5039f9312007b  replication.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
72cb9a7feb098a07a3f6c35f4f88e3ca8f4d339fe5c98064e64c765a3a0d49aa  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
ab3e890600b898ec938c7d31df2ab223048b0c94621bbf8196772c03a7cd0e5f  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Intel(R) Xeon(R) 6973P-C
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
locked g++ d69a8318822fa67c96b1f92613fe7ad5b39ca1d5a7fc2011a2802fd2fa0d1055
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified g++ 400 1771248375
stats g++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.96535 direct_s 10.50534 net 0.84240 cached 0.25171
stats g++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.53121 direct_s 2.70580 net 0.83590 cached 0.45738
stats g++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.43414 direct_s 7.79954 net 0.84468 cached 0.12950
stats g++ 100000000 all budgets 84/16/0 picks 97/3/0 wins/losses 3 0 run 1.00929 incremental_s 3.50657 direct_s 75.95560 net 0.96325 cached 0.95801
stats g++ 100000000 av1 budgets 9/16/0 picks 22/3/0 wins/losses 3 0 run 1.01378 incremental_s 2.07314 direct_s 47.03491 net 0.96980 cached 0.96833
stats g++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.43343 direct_s 28.92069 net 0.95278 cached 0.93704
stats g++ 1000000000 all budgets 0/69/31 picks 86/6/8 wins/losses 10 4 run 1.02719 incremental_s 15.05823 direct_s 670.95805 net 1.00365 cached 1.00371
stats g++ 1000000000 av1 budgets 0/0/25 picks 17/0/8 wins/losses 5 3 run 1.03714 incremental_s 5.04299 direct_s 450.02686 net 1.02504 cached 1.02517
stats g++ 1000000000 haar budgets 0/69/6 picks 69/6/0 wins/losses 5 1 run 1.00691 incremental_s 10.01524 direct_s 220.93119 net 0.96274 cached 0.96147
stats g++ 10000000000 all budgets 0/0/100 picks 86/6/8 wins/losses 10 4 run 1.02719 incremental_s 22.05553 direct_s 6620.98253 net 1.02365 cached 1.02368
stats g++ 10000000000 av1 budgets 0/0/25 picks 17/0/8 wins/losses 5 3 run 1.03714 incremental_s 5.04298 direct_s 4479.94632 net 1.03591 cached 1.03593
stats g++ 10000000000 haar budgets 0/0/75 picks 69/6/0 wins/losses 5 1 run 1.00691 incremental_s 17.01255 direct_s 2141.03621 net 0.99890 cached 0.99889
```

### [Job 162361062904](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/job/162361062904)

```
draw 6d23167f68f20bbd a5e500a0d4fa7b675581960bfb1cb035d6d84620e3f851fc8544ec0eaf51d7fa
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
268136614bc109552e1772df21639c4615509b0e75b6bc17e8d5039f9312007b  replication.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
72cb9a7feb098a07a3f6c35f4f88e3ca8f4d339fe5c98064e64c765a3a0d49aa  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
ab3e890600b898ec938c7d31df2ab223048b0c94621bbf8196772c03a7cd0e5f  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Intel(R) Xeon(R) 6975P-C
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
Ubuntu clang version 21.1.8 (6ubuntu1)
locked clang++ 1437a17c39f19e4a2e1ff4da70a3bd84b60155259f89fb6dde11a0d57e0ef7bb
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified clang++ 400 1740256732
stats clang++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.89601 direct_s 13.60864 net 0.87771 cached 0.20626
stats clang++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.49601 direct_s 5.98024 net 0.92341 cached 0.37794
stats clang++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.40000 direct_s 7.62840 net 0.84493 cached 0.12023
stats clang++ 100000000 all budgets 95/5/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.41035 direct_s 62.38418 net 0.96280 cached 0.95336
stats clang++ 100000000 av1 budgets 20/5/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.01094 direct_s 35.81437 net 0.97255 cached 0.96754
stats clang++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.39941 direct_s 26.56981 net 0.94997 cached 0.93184
stats clang++ 1000000000 all budgets 0/76/24 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 16.01873 direct_s 505.79821 net 0.96930 cached 0.96851
stats clang++ 1000000000 av1 budgets 0/1/24 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 8.14590 direct_s 307.03374 net 0.97415 cached 0.97368
stats clang++ 1000000000 haar budgets 0/75/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 7.87284 direct_s 198.76446 net 0.96190 cached 0.96048
stats clang++ 10000000000 all budgets 0/0/100 picks 99/0/1 wins/losses 1 0 run 1.00025 incremental_s 25.04183 direct_s 4939.93847 net 0.99520 cached 0.99519
stats clang++ 10000000000 av1 budgets 0/0/25 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 8.26350 direct_s 3019.22747 net 0.99727 cached 0.99727
stats clang++ 10000000000 haar budgets 0/0/75 picks 74/0/1 wins/losses 1 0 run 1.00065 incremental_s 16.77833 direct_s 1920.71100 net 0.99197 cached 0.99194
```

### [Job 162361062914](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/job/162361062914)

```
draw 6d23167f68f20bbd a5e500a0d4fa7b675581960bfb1cb035d6d84620e3f851fc8544ec0eaf51d7fa
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
268136614bc109552e1772df21639c4615509b0e75b6bc17e8d5039f9312007b  replication.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
72cb9a7feb098a07a3f6c35f4f88e3ca8f4d339fe5c98064e64c765a3a0d49aa  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
ab3e890600b898ec938c7d31df2ab223048b0c94621bbf8196772c03a7cd0e5f  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Neoverse-N2
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
locked g++ 4b2a1ae15e5c81a3c569e112c0e8f9ba42d21e768c912452b7ce4d0f61c5e1cd
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified g++ 400 2329819817
stats g++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.62720 direct_s 16.66773 net 0.86384 cached 0.32483
stats g++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.68345 direct_s 3.30046 net 0.82845 cached 0.43428
stats g++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.94375 direct_s 13.36727 net 0.87305 cached 0.27554
stats g++ 100000000 all budgets 82/15/3 picks 97/3/0 wins/losses 3 0 run 1.00394 incremental_s 5.00707 direct_s 141.79890 net 0.96917 cached 0.96554
stats g++ 100000000 av1 budgets 7/15/3 picks 22/3/0 wins/losses 3 0 run 1.00956 incremental_s 3.06385 direct_s 55.24112 net 0.95559 cached 0.95335
stats g++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 1.94322 direct_s 86.55778 net 0.97804 cached 0.97439
stats g++ 1000000000 all budgets 0/0/100 picks 25/14/61 wins/losses 75 0 run 1.09805 incremental_s 30.79393 direct_s 1279.35501 net 1.06855 cached 1.06944
stats g++ 1000000000 av1 budgets 0/0/25 picks 21/4/0 wins/losses 4 0 run 1.01036 incremental_s 5.85353 direct_s 527.42894 net 0.99911 cached 0.99910
stats g++ 1000000000 haar budgets 0/0/75 picks 4/10/61 wins/losses 71 0 run 1.17012 incremental_s 24.94040 direct_s 751.92607 net 1.12331 cached 1.12568
stats g++ 10000000000 all budgets 0/0/100 picks 25/14/61 wins/losses 75 0 run 1.09805 incremental_s 30.79389 direct_s 12654.91611 net 1.09500 cached 1.09512
stats g++ 10000000000 av1 budgets 0/0/25 picks 21/4/0 wins/losses 4 0 run 1.01036 incremental_s 5.85353 direct_s 5249.30718 net 1.00922 cached 1.00923
stats g++ 10000000000 haar budgets 0/0/75 picks 4/10/61 wins/losses 71 0 run 1.17012 incremental_s 24.94037 direct_s 7405.60893 net 1.16519 cached 1.16552
```

### [Job 162361063178](https://github.com/metalogiclabs/mathgraph/actions/runs/52482692152/job/162361063178)

```
draw 6d23167f68f20bbd a5e500a0d4fa7b675581960bfb1cb035d6d84620e3f851fc8544ec0eaf51d7fa
486f32b476b8b3f98852daa501b6373400028263ca672912a5acd1bef76a66b4  draw.py
512aff15baff04100f6c5d62676be13fee00f2d364eba2ac7921d8af67386cb9  mgc4.py
268136614bc109552e1772df21639c4615509b0e75b6bc17e8d5039f9312007b  replication.py
80aec835f14b2ee3fb5e6dadf0da72f7f5cd9ccc6b44bcfdbe4a407d5cd52b9d  trial.py
72cb9a7feb098a07a3f6c35f4f88e3ca8f4d339fe5c98064e64c765a3a0d49aa  building.npy
9d4fc80ac5fe60e87ca47cf0647477ed35979072731886e6af7871d3df8987b3  fruits.npy
ab3e890600b898ec938c7d31df2ab223048b0c94621bbf8196772c03a7cd0e5f  home.npy
03c1270ca714a7259c61be02c08c18b60229f821bfced3d909e9742955054dee  score.mjs
d0fad237a461eb61a1e47f5dbb9b48789a82149624143e6cf5562315ebf654d0  Policy.lean
Model name:                              Neoverse-N2
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
Ubuntu clang version 18.1.3 (1ubuntu1)
locked clang++ 5e55ad283fc5c1623468564f8e5261961a6cce37488e7d61cc058db35e5f4d93
'V4.budget_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
'V4.pick_optimal' depends on axioms: [propext, Classical.choice, Quot.sound]
verified clang++ 400 2504582675
stats clang++ 1000000 all budgets 100/0/0 picks 100/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.76323 direct_s 14.31943 net 0.83824 cached 0.27325
stats clang++ 1000000 av1 budgets 25/0/0 picks 25/0/0 wins/losses 0 0 run 1.00000 incremental_s 0.73678 direct_s 4.32292 net 0.85438 cached 0.44092
stats clang++ 1000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.02644 direct_s 9.99651 net 0.83145 cached 0.18431
stats clang++ 100000000 all budgets 81/16/3 picks 85/15/0 wins/losses 15 0 run 1.07277 incremental_s 5.81156 direct_s 117.17630 net 1.01066 cached 1.01204
stats clang++ 100000000 av1 budgets 6/16/3 picks 10/15/0 wins/losses 15 0 run 1.13802 incremental_s 3.78566 direct_s 61.84966 net 1.05567 cached 1.05947
stats clang++ 100000000 haar budgets 75/0/0 picks 75/0/0 wins/losses 0 0 run 1.00000 incremental_s 2.02590 direct_s 55.32664 net 0.96468 cached 0.95763
stats clang++ 1000000000 all budgets 0/0/100 picks 31/50/19 wins/losses 69 0 run 1.11996 incremental_s 28.97231 direct_s 1052.23875 net 1.08487 cached 1.08605
stats clang++ 1000000000 av1 budgets 0/0/25 picks 9/16/0 wins/losses 16 0 run 1.13959 incremental_s 7.34749 direct_s 584.82000 net 1.12252 cached 1.12341
stats clang++ 1000000000 haar budgets 0/0/75 picks 22/34/19 wins/losses 53 0 run 1.09601 incremental_s 21.62481 direct_s 467.41875 net 1.04117 cached 1.04207
stats clang++ 10000000000 all budgets 0/0/100 picks 31/50/19 wins/losses 69 0 run 1.11996 incremental_s 28.97226 direct_s 10402.86329 net 1.11631 cached 1.11648
stats clang++ 10000000000 av1 budgets 0/0/25 picks 9/16/0 wins/losses 16 0 run 1.13959 incremental_s 7.34749 direct_s 5814.52340 net 1.13785 cached 1.13795
stats clang++ 10000000000 haar budgets 0/0/75 picks 22/34/19 wins/losses 53 0 run 1.09601 incremental_s 21.62477 direct_s 4588.33990 net 1.09016 cached 1.09036
```
