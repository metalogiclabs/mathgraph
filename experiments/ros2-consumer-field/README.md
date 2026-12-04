# Check what the ROS 2 consumer read

Compare the values returned by the installed MCAP ROS 2 decoder to an independent deserialization of each recording's declared ROS message definition and CDR payload. Pass the files in the order the application reads them. A shared decoder factory is the default. Use a copy of the application environment with its actual MCAP decoder installed. Add the comparison dependency if needed. The command reads the recordings locally and writes a JSON receipt to standard output.

```bash
python -m pip install 'rosbags==0.11.11'
python check_recordings.py first.mcap second.mcap
```

Exit 0 means every encountered message matched on the measured inputs. Exit 1 records a demonstrated mismatch, with the first differing field, expected value, observation, file index, timestamp, topic, schema and payload digests. Exit 2 records incomplete evidence. Use `--factory-scope file` to measure the same files with a fresh decoder factory for each file. Per-file digests cover the consumed record data and schema identity. The receipt records selected decoder and checker source hashes. It does not attest every installed dependency. To test the field values promised by a separately selected ROS distribution, add an explicit reference. The receipt names the selected distribution and hashes each reference definition it used.

```bash
python check_recordings.py --reference-store ros2_iron first.mcap second.mcap
```

For a custom message, supply its separately versioned .msg source. Repeat the option for additional types and dependencies. The receipt hashes the files used as the reference.

```bash
python check_recordings.py --reference-msg robot_msgs/msg/Status=interfaces/Status.msg first.mcap second.mcap
```

The [225-message transfer](../ros2-independent-transfer/results.md) exercises this path on the ROS project's paired SQLite and MCAP files.

The default checks consistency with the recording's embedded definition. Choose an external distribution only when it defines the message contract you intend to test. A private message absent from that registry remains unverified. For a known example, see the [original transfer protocol](../ros2-recording-transfer/protocol.md) and [results](../ros2-recording-transfer/results.md).

The checker handles self-describing ROS 2 `ros2msg` schemas with CDR data and fields both implementations can represent. Unsupported messages and unreadable, missing or empty files are reported as incomplete. A confirmed mismatch remains visible if other messages could not be checked. Recordings with external message definitions, application conversions and downstream transformations require a witness at the corresponding API boundary. Treat the reader, file inputs and local Python installation as trusted for execution.

## Qualified results

Both [clean runners](https://github.com/metalogiclabs/mathgraph/actions/runs/47259210624) agreed across 11 controlled states. Ordinary automatic tests, strict APatch and MathGraph each made every expected decision when given the same observations. The optional shared cache reduced full observer executions from 22 to 7 per tool per runner. A controlled application axis swap left the decoder at 9/9 and corrupted 2 of 4 motion commands at the application output.

## Field comparison

At pinned RoboOrchardLab revision `c2e558a` the same public bags and independently deserialized values are used across ordinary automatic tests, APatch 0.8.55 configured to block broken and drifted specifications, and the MathGraph native gate. Each receives the same executable supplier and downstream observations. The frozen nine-case supplier book and its observer are regenerated or copied byte-for-byte. The separate downstream check runs the original RoboOrchard reader and reset context under both shared and fresh lifetimes. The experiment rebuilds enrollment on each runner. It measures scripted setup and gate timings. Human adoption effort remains unmeasured.

The trial covers eleven states including released and repaired decoder dependencies, unrelated and repeated changes, restoration, and withdrawal of each witness in isolation. A labeled synthetic edit swaps the downstream linear x/y axes after decoding. A private reference observer stays available to adjudicate the underlying behavior when the gate loses its own evidence. The two upstream recordings, the proposed fix, and the downstream revision are previously known controls. Later downstream changes require prospective scoring.

All three arms first have a fresh-replay policy and separately have access to the same optional content-addressed observer cache. They execute their actual gate under both policies. The cache binds declared files, expected values, selected source and runtime within a single host and run. It never reuses UNKNOWN. Its savings are shared. Tool order rotates by state and policy. The three arms share one scripted setup per runner. The setup stages include different work and are reported individually.

A supplemental 32-sequence qualification holds an A → B → A recording order while varying local ID reuse, type name, field order and numeric payload. Each sequence is checked with both factory lifetimes. The released and repaired decoders also read two public robot recordings. Missing, empty and unsupported recordings exercise UNKNOWN. The matrix and the downstream axis swap are designed controls, not independently discovered defects.

The Actions workflow runs the same source on x86-64 and ARM64, then verifies per-state, per-message, per-claim and portable-checker agreement before emitting a combined report. To run locally from a checkout of this branch, use Python 3.12 and two Git checkouts at the pinned revisions:

```bash
bash experiments/ros2-consumer-field/run.sh /tmp/ros-field-run /path/to/RoboOrchardLab /path/to/RoboOrchardCore
```

Use a new work directory. The core pin is `1b6df5bd5659e2deaa679b8354b68f324af3da9c`. The script downloads dependencies and the three public SQLite bags, verifies the frozen input digests, and writes machine-readable results under `result/`. The two MCAP wheels are checked against their SHA-256 before their source is used. The proposed decoder repair and public fixture data originate from Foxglove MCAP. See the accompanying license and [upstream PR](https://github.com/foxglove/mcap/pull/1970).
