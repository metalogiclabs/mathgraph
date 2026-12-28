# What can a SLAM log establish?

This experiment separates three questions.

1. Can an auditor reproduce the filter's association decision?
2. Can the recorded scan itself establish that a decision must be wrong?
3. Does rejecting a suspect association reduce trajectory error?

The [workflow](../../.github/workflows/bailey-evidence.yml) is the executable recipe. It uses GNU Octave with the original [OpenSLAM package](https://openslam-org.github.io/bailey-slam.html) at `2b4c1fcafac9759612d1af6a4f4807a8626b0f95`, system Python with NumPy and Lean 4.19. No upstream source is included. Check the authors' research-use terms before reuse.

## Reproduction

With a clean pinned checkout in `$BAILEY`, run from this directory on Ubuntu 24.04.

```sh
lean -DwarningAsError=true Evidence.lean
/usr/bin/python3 -m unittest -v test_evidence
bash regression.sh "$BAILEY"
bash trial.sh "$BAILEY" 1 1 101 103 107
bash trial.sh "$BAILEY" 2 2 1709 1721 1723 1733 1741
octave-cli -qf --path "$BAILEY/ekfslam_v2" --eval 'for s=[1709 1721 1723 1733 1741 3101:3120], paired(s); end' > pairs.log
/usr/bin/python3 paired_score.py < pairs.log
```

The regression isolates a sequential-update name error on temporary copies. All trajectory runs use untouched native EKF functions, estimated associations, batch mode, ordinary covariance and a headless custom driver. V2 normally uses known associations. The custom driver deliberately exercises the gate in both versions. Discrete scan timing, path and synthetic layouts are controlled by the driver.

## Decision evidence

`predict.py` sees measurements and pre-decision state. It projects the two marginal covariance blocks into measurement space. For projected errors U and V, the innovation covariance S lies between R and R + 2(A+B), where A and B are marginal covariances. The difference between the upper bound and S is the covariance of U−V. The filter assumes independent additive sensor noise R. Inverting positive definite matrices reverses this order and log determinant is monotone. This yields conservative bounds on normalized innovation squared and the association score. A candidate with a guaranteed match must also beat every possible rival. A callback reveals a projected symmetric cross term when interval comparisons alone fail.

The read count measures cross terms disclosed to the decision routine. The adapter has the full covariance and checks positive semidefiniteness. Data compression, runtime gains and global optimality of the greedy order are untested. Exact ties and near ties can return unknown. Floating-point guards are heuristic. The Lean proofs cover idealized integer inequalities and an independent-record model for disclosure, without proving numerical code or treating all covariance completions as independent. Setting all cross blocks to zero is an alternative positive semidefinite prior with the same marginals. Its changed decisions demonstrate insufficiency of those marginals in a single step.

## Independent checks

`score.py` joins predictions to native decisions only after prediction. It tracks the identity that created each entry. A wrong match attaches a return to an entry born from another feature. A duplicate creation is scored separately. The simulated second channel measures distance from each returning landmark to two fixed anchors, with a hard ±25 mm error per reading. A difference above 50 mm plus numerical guard vetoes an identity. Two equal ranges can come from distinct points, including mirror points across the anchor line. A compatible reading never proves identity. This added channel requires instrumented features or equivalent independent sensing. It is unavailable in ordinary range-bearing logs.

`paired.m` uses the same controls and sensor stream in each arm, changing only which matched returns enter the update. The two-range arm has no access to true IDs in its veto. The scan-only arm drops all repeated matches to an ID within a scan. The scan bound assumes at most one return per true static landmark. A repeated group proves an error exists but does not identify which member is correct. Withholding all members can remove useful data. The position statistic pools squared 2D error in the simulator frame over 1,040 steps per seed without alignment. First five seeds cross-check prior baseline counts. The separate 20 seeds are a paired synthetic stress test on 36 cm landmark pairs, not field validation.
