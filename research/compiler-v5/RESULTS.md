# V5 qualification · 29 December 2026

[Protocol and scope](README.md) · [Lean certificate](Fit.lean) · [Original run](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252) · [Independent rescore](https://github.com/metalogiclabs/mathgraph/actions/runs/52487164002)

## Mixed reuse, including fit and proof

Each cohort has 100 kernels. Ratios use summed measured setup and projected execution seconds. Values above one favor V5. These are throughput ratios, not percentages of elapsed time saved. No population weighting or confidence bounds. The pooled result sums times across different hosts and is descriptive only.

| Host and compiler | Cohort | Bypassed | Vs direct | Vs full search |
|---|---|---:|---:|---:|
| x86 GCC | 0 | 69 | 1.046124 | 1.005970 |
| x86 GCC | 1 | 69 | 1.022464 | 1.004637 |
| x86 Clang | 0 | 100 | 0.998885 | 1.019237 |
| x86 Clang | 1 | 100 | 0.999099 | 0.948070 |
| Arm GCC | 0 | 50 | 1.050335 | 1.002962 |
| Arm GCC | 1 | 50 | 1.091505 | 1.002266 |
| Arm Clang | 0 | 50 | 1.078773 | 1.003619 |
| Arm Clang | 1 | 50 | 1.073873 | 1.003129 |

Both cohorts used a policy fixed by SHA-256 before draw. Total projected seconds across eight jobs were 21418.137 direct, 20360.342 full, 20361.655 warm V5 and 20375.152 cold V5. Bypassing 538 of 800 searches gave 1.05119× over direct and 0.99927× relative to full. The pooled advantage over full search did not replicate. Cohort 0 reached 1.00657× and cohort 1 reached 0.99253× relative to full. Tiny differences are vulnerable to timing noise.

The x86 Clang branch always bypassed. It avoided loss in cohort 0 versus full, but in cohort 1 full search cost 1941.252 seconds versus 2047.583 for V5. This is a counterexample to treating the archived backend rule as a general law. On Arm, the learned gate used only the high reuse bit to determine its final action, although it also inspected architecture.

## Retrospective check

A separate Actions job downloaded and used Python to rescore all eight sealed artifact sets via Actions, recovering the primary totals within a microsecond of their rounded values. It also evaluated a simple reuse-only rule after the trial, with free dispatch and no fit. Run full at 1B and 10B and direct otherwise. The projected total 20266.763 seconds beats V5 by about 0.53% in time. This comparison is exploratory. Keep the gate frozen and compare that rule prospectively on applications with measured reuse. No claim that the extra distinctions or proof reduce latency universally. Compilation, logging and the projection model remain outside the kernel proof.

Columns are job, direct, full, reuse-only, cold V5 and reuse-only / cold V5.

```
verified v5-0-ubuntu-24.04-arm-clang++ 2729.890876 2539.71103 2528.934186 2530.551716 reuse_only_vs_v5 0.999361
verified v5-0-ubuntu-24.04-arm-g++ 3350.002984 3198.907495 3187.805153 3189.461231 reuse_only_vs_v5 0.999481
verified v5-0-ubuntu-latest-clang++ 1612.856035 1645.717293 1630.291534 1614.655689 reuse_only_vs_v5 1.009684
verified v5-0-ubuntu-latest-g++ 2562.976275 2464.598859 2452.662451 2449.972949 reuse_only_vs_v5 1.001098
verified v5-1-ubuntu-24.04-arm-clang++ 3034.061608 2834.185935 2823.602967 2825.344967 reuse_only_vs_v5 0.999383
verified v5-1-ubuntu-24.04-arm-g++ 3740.357739 3434.553132 3425.131835 3426.789088 reuse_only_vs_v5 0.999516
verified v5-1-ubuntu-latest-clang++ 2045.737265 1941.252116 1925.033405 2047.582685 reuse_only_vs_v5 0.940149
verified v5-1-ubuntu-latest-g++ 2342.253766 2301.416224 2293.3015 2290.793688 reuse_only_vs_v5 1.001095
```

## Receipts

- [v5-0-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18130776233) sha256:7f6fd7da8cfd73d651e3c75fb7adc48ef9d88580a3946519a5f70eed3de6da25
- [v5-1-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18130510918) sha256:baf0b486f21461bfb92bb07eb36426f37603ec5b3c13610ce91a1fd68c9892c9
- [v5-1-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18130326341) sha256:16327a7eb794fe9ed22033bbcd81cd474f640a5435ef9229904dc23dc0e3ca62
- [v5-1-ubuntu-24.04-arm-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18130073229) sha256:8feacb40c37a2cd5084479d367a31ca1b7c90b624725fab258a5f9595239d414
- [v5-0-ubuntu-latest-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18129932429) sha256:5f473bfe92bc5779238e9f16b1619c75c0ce037da6dcd15655b76cf264d3d0ce
- [v5-1-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18129543526) sha256:c99a5f1d2338ebfd533d77831b106074a7f154819185329241f43a3b425f59d6
- [v5-0-ubuntu-latest-clang++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18129458046) sha256:477c9d3d73a061b9ef3840bf7537eef032d2e598855ed7161d787b8dd28cb3a0
- [v5-0-ubuntu-24.04-arm-g++](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/artifacts/18129039002) sha256:6418ac4ec3527c1e4752d9cfeaa16aaf07e817f2d84878aa5117bc11f3f6f1de

In each stats row seconds are direct, full, warm V5 and cold V5. The two cold ratios and two warm ratios use direct and full as respective numerators. Funded wins and losses compare per-job execution and search including gate dispatch against direct, before shared policy setup.

### [Job 162374825858](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825858)

```
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 0 519ea86f1be6e5ad1218879e15e5055f049c7c2a1585f449c423209e34a6f0d5
Model name:                              AMD EPYC 7763 64-Core Processor
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
locked deployment.json fcf95fa072b913b4f4487084d8ddc53e75b633783e24375a68486a2ffc078824
locked plans.json 092e70fe8d2da4fb56c980e173362ea70bd6e0e85c6b023095e403aa1eb01426
locked timings.json b08c1ebec2d7dfaee11df7f93b70e3d6a288db481dce3523a77dd251f3f2de38
verified 74920882117462 7 g++ false 1797218665
stats mixed skip 69 fields 288 fundedWinsLosses 8 23 seconds 2562.976275 2464.598859 2448.175730 2449.972949 coldVsDirectFull 1.046124 1.005970 warm 1.046892 1.006708
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 14.472375 38.638568 14.472784 16.270003 coldVsDirectFull 0.889513 2.374835 warm 0.999972 2.669740
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 112.325887 133.087927 112.326094 114.123313 coldVsDirectFull 0.984250 1.166177 warm 0.999998 1.184835
stats 1000000000 skip 75 fields 475 fundedWinsLosses 10 15 seconds 1001.903267 991.718469 975.833900 977.631119 coldVsDirectFull 1.024828 1.014410 warm 1.026715 1.016278
stats 10000000000 skip 0 fields 475 fundedWinsLosses 14 86 seconds 9897.677071 9578.023889 9578.024192 9579.821410 coldVsDirectFull 1.033180 0.999812 warm 1.033374 1.000000
```

### [Job 162374826178](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374826178)

```
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 1 305d96c24ae1e187772bc40c9b8d042c6f6f11c2d8bf32e0274a865815b473d8
Model name:                              INTEL(R) XEON(R) PLATINUM 8573C
g++ (Ubuntu 15.2.0-16ubuntu1) 15.2.0
locked deployment.json ca7e5560dab293a102c8be0e1dd986a95a66dd05b934314b6ab46124482d9782
locked plans.json 3d2d9039b883742f8299d0548330d42fec028d61fa44a381d9b249f0adfc00f8
locked timings.json cb72bde11a07a4c99c1dbfdb86362a48d9c54b389b65a8a3c55d7028a86e2e57
verified 74920882117462 7 g++ false 1386716704
stats mixed skip 69 fields 287 fundedWinsLosses 5 26 seconds 2342.253766 2301.416224 2289.406971 2290.793688 coldVsDirectFull 1.022464 1.004637 warm 1.023083 1.005246
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 11.960776 31.081813 11.961044 13.347761 coldVsDirectFull 0.896089 2.328616 warm 0.999978 2.598587
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 87.261064 103.679901 87.261189 88.647906 coldVsDirectFull 0.984356 1.169570 warm 0.999999 1.188156
stats 1000000000 skip 75 fields 475 fundedWinsLosses 8 17 seconds 771.809145 763.662525 749.660610 751.047327 coldVsDirectFull 1.027644 1.016797 warm 1.029545 1.018678
stats 10000000000 skip 0 fields 475 fundedWinsLosses 11 89 seconds 7617.289949 7363.488758 7363.488944 7364.875661 coldVsDirectFull 1.034273 0.999812 warm 1.034467 1.000000
```

### [Job 162374825816](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825816)

```
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 0 519ea86f1be6e5ad1218879e15e5055f049c7c2a1585f449c423209e34a6f0d5
Model name:                              INTEL(R) XEON(R) PLATINUM 8573C
Ubuntu clang version 21.1.8 (6ubuntu1)
locked deployment.json 9b5078916f7dd0d3d9fcafd6673b694e8bd9b2b21fcb5a07db5903427ff16810
locked plans.json 194191a46eca411511084f8f7194ca483d03fec6012ad6bd7a152cb20fc356fc
locked timings.json 869889ac12f8534b496bad0cc1ba291ec079ab2a0219ba4b998dfed2e53afad6
verified 74920882117462 7 clang++ false 1798593296
stats mixed skip 100 fields 200 fundedWinsLosses 0 0 seconds 1612.856035 1645.717293 1612.857096 1614.655689 coldVsDirectFull 0.998885 1.019237 warm 0.999999 1.020374
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 17.850231 48.585401 17.850940 19.649533 coldVsDirectFull 0.908430 2.472598 warm 0.999960 2.721728
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 78.791900 109.848987 78.792067 80.590660 coldVsDirectFull 0.977680 1.363049 warm 0.999998 1.394163
stats 1000000000 skip 100 fields 300 fundedWinsLosses 0 0 seconds 632.807077 666.790674 632.807532 634.606125 coldVsDirectFull 0.997165 1.050716 warm 0.999999 1.053702
stats 10000000000 skip 100 fields 300 fundedWinsLosses 0 0 seconds 6172.958840 6236.207544 6172.959043 6174.757636 coldVsDirectFull 0.999709 1.009952 warm 1.000000 1.010246
```

### [Job 162374825824](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825824)

```
Lean (version 4.28.0, x86_64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 1 305d96c24ae1e187772bc40c9b8d042c6f6f11c2d8bf32e0274a865815b473d8
Model name:                              AMD EPYC 7763 64-Core Processor
Ubuntu clang version 21.1.8 (6ubuntu1)
locked deployment.json 5fa62f106e0e48ae579c90fbc4a6badea02d0aba6f65fb5943e85e4535397d19
locked plans.json 9d80ab517113a77748342abd625371461c24d3e562d33156ebf0b7a11b232372
locked timings.json d1cbf58a0a520f30d5db0b8a057d3afb46c9cdcf05b329c53b26f8af5838a61d
verified 74920882117462 7 clang++ false 1844744725
stats mixed skip 100 fields 200 fundedWinsLosses 0 0 seconds 2045.737265 1941.252116 2045.737940 2047.582685 coldVsDirectFull 0.999099 0.948070 warm 1.000000 0.948925
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 27.248583 60.435561 27.249061 29.093806 coldVsDirectFull 0.936577 2.077266 warm 0.999982 2.217895
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 90.605193 122.074403 90.605385 92.450130 coldVsDirectFull 0.980044 1.320435 warm 0.999998 1.347320
stats 1000000000 skip 100 fields 300 fundedWinsLosses 0 0 seconds 666.574377 682.427510 666.574726 668.419471 coldVsDirectFull 0.997240 1.020957 warm 0.999999 1.023782
stats 10000000000 skip 100 fields 300 fundedWinsLosses 0 0 seconds 6426.266210 6285.958577 6426.266428 6428.111173 coldVsDirectFull 0.999713 0.977886 warm 1.000000 0.978167
```

### [Job 162374825908](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825908)

```
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 0 519ea86f1be6e5ad1218879e15e5055f049c7c2a1585f449c423209e34a6f0d5
Model name:                              Neoverse-N2
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
locked deployment.json 5c8512544b650fae2587cbfd6b29a0855f76f667473cbe8f328ca8b046253e53
locked plans.json fd211518080ce16eff77805bfa728759914f0776d4149f2f9c9e3521beb75330
locked timings.json 50c44095294b1e8458243f473c5a8ecdf1eff99afd20834d4c82f10bd67bcf0c
verified 74920882117462 7 g++ true 1655291175
stats mixed skip 50 fields 150 fundedWinsLosses 30 20 seconds 3350.002984 3198.907495 3187.805939 3189.461231 coldVsDirectFull 1.050335 1.002962 warm 1.050880 1.003483
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 15.352023 43.167663 15.352393 17.007684 coldVsDirectFull 0.902652 2.538127 warm 0.999976 2.811787
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 143.763794 161.588516 143.763981 145.419273 coldVsDirectFull 0.988616 1.111191 warm 0.999999 1.123985
stats 1000000000 skip 0 fields 200 fundedWinsLosses 68 32 seconds 1311.143527 1238.141720 1238.141998 1239.797290 coldVsDirectFull 1.057547 0.998665 warm 1.058961 1.000000
stats 10000000000 skip 0 fields 200 fundedWinsLosses 68 32 seconds 12984.940860 12003.673763 12003.673977 12005.329269 coldVsDirectFull 1.081598 0.999862 warm 1.081747 1.000000
```

### [Job 162374825827](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825827)

```
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 1 305d96c24ae1e187772bc40c9b8d042c6f6f11c2d8bf32e0274a865815b473d8
Model name:                              Neoverse-N2
g++ (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0
locked deployment.json 27aee6ac7a46ebfe0ee13601ff92a603dd7a367629f4199ee25d94948410847e
locked plans.json 1b54934d9b9912fa63d1c50df2f05c304bcc827b2d69c6065f45e63b99d816c0
locked timings.json 28ec6efdcc9ba90b45651c002daf6cc38b83e5c646eea877e3e28e0e3a8c1028
verified 74920882117462 7 g++ true 1656569120
stats mixed skip 50 fields 150 fundedWinsLosses 42 8 seconds 3740.357739 3434.553132 3425.132519 3426.789088 coldVsDirectFull 1.091505 1.002266 warm 1.092033 1.002750
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 15.646704 42.019976 15.647018 17.303587 coldVsDirectFull 0.904246 2.428397 warm 0.999980 2.685494
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 143.253925 156.877943 143.254049 144.910618 coldVsDirectFull 0.988567 1.082584 warm 0.999999 1.095103
stats 1000000000 skip 0 fields 200 fundedWinsLosses 82 18 seconds 1303.319565 1201.041282 1201.041507 1202.698076 coldVsDirectFull 1.083663 0.998622 warm 1.085158 1.000000
stats 10000000000 skip 0 fields 200 fundedWinsLosses 82 18 seconds 12903.975968 11642.674674 11642.674860 11644.331429 coldVsDirectFull 1.108177 0.999858 warm 1.108334 1.000000
```

### [Job 162374825869](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825869)

```
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 0 519ea86f1be6e5ad1218879e15e5055f049c7c2a1585f449c423209e34a6f0d5
Model name:                              Neoverse-N2
Ubuntu clang version 18.1.3 (1ubuntu1)
locked deployment.json f237027edf49f949169bf03a4c13513cc8748fbc2e4114e4e0867484d16325f1
locked plans.json 0acf55559488688ec4e12af3854d71349c3d36435ed76b237b54c8d4d446e370
locked timings.json 0f9f211fda908b9928017886dc2dbab274e0b8d88270621cec070c2846e84d52
verified 74920882117462 7 clang++ true 1616875399
stats mixed skip 50 fields 150 fundedWinsLosses 30 20 seconds 2729.890876 2539.711030 2528.934840 2530.551716 coldVsDirectFull 1.078773 1.003619 warm 1.079463 1.004261
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 14.000316 39.133622 14.000621 15.617496 coldVsDirectFull 0.896451 2.505755 warm 0.999978 2.795135
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 116.406148 132.843959 116.406297 118.023172 coldVsDirectFull 0.986299 1.125575 warm 0.999999 1.141209
stats 1000000000 skip 0 fields 200 fundedWinsLosses 63 37 seconds 1047.368257 984.756114 984.756336 986.373212 coldVsDirectFull 1.061838 0.998361 warm 1.063581 1.000000
stats 10000000000 skip 0 fields 200 fundedWinsLosses 67 33 seconds 10356.989351 9503.877665 9503.877827 9505.494703 coldVsDirectFull 1.089579 0.999830 warm 1.089765 1.000000
```

### [Job 162374825835](https://github.com/metalogiclabs/mathgraph/actions/runs/52486777252/job/162374825835)

```
Lean (version 4.28.0, aarch64-unknown-linux-gnu, commit 7e01a1bf5c70fc6167d49c345d3bf80596e9a79b, Release)
'minimum' depends on axioms: [propext, Quot.sound]
draw 440620f14e220f55 1 305d96c24ae1e187772bc40c9b8d042c6f6f11c2d8bf32e0274a865815b473d8
Model name:                              Neoverse-N2
Ubuntu clang version 18.1.3 (1ubuntu1)
locked deployment.json d78fab60dc6cc90599f45ed7f97d95cbb1f23a9d85471e030d84e4be547253fe
locked plans.json 0af7a29d9a801ba0c0008333a72db6719e16fee1b28fde83a44365515617238d
locked timings.json 4684e35ed77254adf1b17d4fe3f15f4c07c73873f4111222f6d60674b0d7a026
verified 74920882117462 7 clang++ true 1741323008
stats mixed skip 50 fields 150 fundedWinsLosses 32 18 seconds 3034.061608 2834.185935 2823.603644 2825.344967 coldVsDirectFull 1.073873 1.003129 warm 1.074535 1.003748
stats 1000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 14.119537 40.724244 14.119868 15.861191 coldVsDirectFull 0.890194 2.567540 warm 0.999977 2.884180
stats 100000000 skip 100 fields 100 fundedWinsLosses 0 0 seconds 114.011241 132.046351 114.011365 115.752688 coldVsDirectFull 0.984955 1.140763 warm 0.999999 1.158186
stats 1000000000 skip 0 fields 200 fundedWinsLosses 65 35 seconds 1022.117641 962.247325 962.247554 963.988877 coldVsDirectFull 1.060300 0.998193 warm 1.062219 1.000000
stats 10000000000 skip 0 fields 200 fundedWinsLosses 66 34 seconds 10103.181636 9264.257060 9264.257249 9265.998572 coldVsDirectFull 1.090350 0.999812 warm 1.090555 1.000000
```
