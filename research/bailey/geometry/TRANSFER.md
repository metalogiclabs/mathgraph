# Held-out robot experiment

Use the same [recordings and filters](README.md). The correction for each target is derived from other robots in its recording. Every donor stops training by the earliest test start in that recording. The target contributes its recording boundaries to synchronization and its own measurements to localization. It contributes no calibration votes to its own correction.

A donor must have 80 stationary-command intervals with nonzero forward speed and pass the anonymous range interpretation check. Require at least two distinct eligible peers to switch the depth interpretation. For a moving turn require at least two peers whose speed and yaw magnitude bounds contain the command. Take the median of the peer predictions. Keep turns in place unchanged.

All predictions precede reference access. The primary comparison uses the original midpoint with 120-second map resets. Secondary checks use four overlapping temporal splits and a single continuous map from the midpoint for active robots. Continuous scores may use different reference coverage because there is only one alignment. The controls are motion alone, depth alone and the original command and measurement model. No oracle switch or hidden selection by future error.

This is retrospective cross-robot transfer within a shared environment. Robot 4 in recording 9 had insufficient local turn votes and motivated the experiment. The replay is offline.

## Reference sensitivity

The continuous transfer test had one regression. On recording 9 robot 4 the estimate accumulated no barcode-identity mismatches but scored over seven metres of error. Inspection of that session motivated this separate retrospective diagnostic. Preserve the original result.

For each active robot, record heading as well as planar position. Re-express the very same trajectory using the original alignment and the first scored observations at least 15, 30 and 60 seconds after the start. Use the same evaluation tail for all four choices. Each alignment is a single reference pose. No fitted transformation, optimization over reference data or EKF rerun is involved. The four scores quantify sensitivity to initialization. Do not substitute the most favorable anchor for the primary outcome.

The audit also compares observed barcode bearings with bearings implied by surveyed positions and the recorded pose, and finds the largest short-interval position jump in the first 120 seconds. A discontinuity can have multiple causes. Treat this result as a property of the pinned input files. Do not infer an error in the canonical archive, identify a faulty component or discard measurements without further evidence.
