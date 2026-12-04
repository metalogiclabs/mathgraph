# What the fourth recording changed

The [selection protocol](protocol.md) froze one previously unscored public file, four playback orders and two decoder lifetimes before the payload was opened. The predeclared checker and its source hash remain available at [the original commit](https://github.com/metalogiclabs/mathgraph/blob/8531fd6b7f54bd5d3ff5a3f94de940842c41c457/experiments/ros2-consumer-field/check_recordings.py). The original [two-architecture field study](https://github.com/metalogiclabs/mathgraph/actions/runs/47259210624) remains separately reproducible.

The preregistered conversion exited 1 with a missing Parameter definition and left a 44-byte MCAP. Every one of the 16 combinations returned UNKNOWN. The SQLite source has 20 messages. A conversion failure leaves the prospective endpoint unresolved.

## Diagnostic controls after seeing the conversion failure

We wrote all SQLite message bytes, timestamps and all three topics into two MCAP containers, retaining the source schema registration order. One had the original embedded definitions. The other substituted the standard ROS 2 Iron definitions. Both retained all twenty original payloads. The file is named talker-iron and its SQLite schema table says rolling. Iron is an explicitly chosen reference whose definitions deserialized all twenty payloads. The comparison measures field values against that reference. This is public converter test data and has no demonstrated deployment impact.

Ten messages are logs. Their embedded definition contains only `uint8 level`. In the first, the native decoder using that definition reported level 251. The external reference read level 20 and recovered the timestamp, publisher, text, source file, function and line. The corrected checker binds this difference to the payload hash, field, recording order, timestamp and both schema identities. On the ten log messages the incomplete layout persists even after the separate schema-cache repair.

The control with standard embedded definitions exposed a fault in our own frozen checker. It treated five named ROS severity constants as serialized fields. Fourteen trials with independently correct output were falsely rejected. The correction enumerates the fields on the wire. With the repaired decoder, all eight orders and lifetimes passed on the full definitions. On the original embedded definitions, all eight failed against the separately selected Iron reference. These controls use the same 20 payloads.

| Measurement | Released decoder | Repaired decoder |
| --- | --- | --- |
| Frozen checker, preregistered conversion | 8 UNKNOWN | 8 UNKNOWN |
| Frozen checker, original definitions copied | 1 FAIL, 7 UNKNOWN | 8 UNKNOWN |
| Frozen checker, full definitions substituted | 8 FAIL | 8 FAIL |
| Corrected checker, original definitions copied, external Iron reference | 8 FAIL | 8 FAIL |
| Corrected checker, full definitions substituted, external Iron reference | 6 PASS, 1 FAIL, 1 UNKNOWN | 8 PASS |

The remaining UNKNOWN on the released decoder is a native decoding exception on an otherwise readable ROS payload. All 32 post-discovery decisions made with the external reference agreed with a separate scorer that checked the original SQLite topic, type, timestamp, payload and standard wire fields. That scorer shares the rosbags Iron definitions and deserializer. Agreement is independent of the checker implementation and MCAP container, within that reference. These measurements reuse one held-out recording. A future downstream revision and a new blind transfer for the revised checker remain open.

Reproduce using the existing field study checkout and its Python environment. The two-architecture workflow fetches the original checker by commit, verifies its SHA-256, runs `qualify.py` and archives every decision. The source fixture and both control outputs are checked against original SQLite message data. Tool decisions and protocol versions remain separate in the receipts.
