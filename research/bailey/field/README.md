# Field replay protocol

Source data from K. Y. K. Leung, Y. Halpern, T. D. Barfoot and H. H. T. Liu, “The UTIAS Multi-Robot Cooperative Localization and Mapping Dataset”, IJRR 30(8), 969–974 (2011). [Publisher](https://asrl.utias.utoronto.ca/datasets/mrclam/) · [mirror](https://github.com/doclorenzo/SLAM-Project/tree/729e8e35c27e9cfcd86ecefa294fca86aa59e576/data/raw).

Run node test.cjs then node run.cjs /path/to/MRCLAM_Dataset1 1 1. The workflow repeats this for every robot and recording. The original synthetic tests are separate. This is an independent JavaScript EKF implementation of Bailey-style range and bearing gating for differential-drive robots. It does not execute the original MATLAB package.

We used dataset 1 robot 1 as a pilot. We checked barcode counts, timestamps and input availability across all sessions before freezing the four policies. Other sessions share sites, robots and sometimes landmarks. They are held out by session, not statistically independent environments.

- Use only recognized static barcodes for eligibility. Evaluate identity relative to each entry's first detection. A decoded label could itself be wrong.
- Group identical timestamps only. Fail on repeated static barcode within a group. No time tolerance. A scan split across milliseconds can lose evidence.
- Base selects minimum NIS plus log determinant among candidates below NIS 4. It creates a feature if all NIS exceed 25. Drop withholds every repeated assignment. Best retains the lowest score per repeated ID. Bit rejects conflicting barcode low bits. Only Bit consumes an identity cue during filtering. Its agreement with barcodes is partly by construction. Vicon supplies a separate localization outcome.
- Start with an empty map every 120 seconds from the first odometry timestamp. Midpoint integration of held speed and turn commands. Process variance rates are 0.01 m²/s and (π/60)² rad²/s. Independent measurement standard deviations are 0.1 m and one degree. Scalar updates share a frozen linearization and correct each residual for earlier updates. Map growth follows updates.
- Vicon is read after estimation. Use the interpolated start pose only for coordinate alignment, with no subsequent fit. Skip unavailable reference or interpolation gaps over 250 ms. Score planar RMSE pooled over eligible static observation timestamps. Repeated-ID errors are lower bounds conditional on valid unique labels. New duplicates are counted separately.

This experiment tests short episodes with a fresh map. It cannot establish long-duration drift performance, barcode-free performance of the bit arm or generalization to a different sensor family.
