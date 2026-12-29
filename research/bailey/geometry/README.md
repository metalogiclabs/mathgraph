# Turn response and depth interpretation

This extends the [UTIAS MR.CLAM replay](../field/README.md) with unchanged midpoint, alignment, static-class filtering and EKF settings. The earlier public [guard](../guard/README.md) is the comparison. Recording 9 robots 1, 2, 3 and 5 informed the design. Prior baseline results exist for all recordings. Treat this as retrospective investigation.

A 24.5-second in-place spin in recording 9 robot 5 showed range changing with bearing. Under a level pinhole camera model, projected height is proportional to inverse forward depth. Converting forward depth to planar radius requires division by cosine of bearing. This is a testable interpretation. The camera implementation is not established by these data. We also test the opposite multiplication and absolute range error against Vicon and surveyed positions without a filter.

The motion fit takes earlier anonymous steady-turn votes wholly inside one command. Preserve in-place rotations. At least 80 moving votes are required. Stay inside observed speed and absolute rate bounds. Compare multiplicative gain, common signed turn magnitude and fixed curvature. Keep the original sensor covariance for all comparisons. The constant-rate hypothesis is specific to a narrow operating regime and is unsuitable as a generic actuation model.

The factorial replay tests each motion fit with both range interpretations. Select changes radial interpretation only if at least two thirds of at least 20 qualifying adjacent singleton pairs favor it before the split. Restricted requires both projection support and a moving fit. No held-out labels or Vicon values choose a policy. Session scores are pooled at observations and episodes are views of the same runs. The numerical controls and Lean scalar lemmas do not prove the sensor model or EKF implementation.

Run the [workflow](../../../.github/workflows/bailey-geometry.yml) or use node test.cjs, then node run.cjs /path/to/MRCLAM_Dataset9 9 5. The summary expects one JSON per robot and recording. External data and Bailey's original code are not distributed here.
