# A shared decoder on 225 messages from ROS 2's own recordings

The ROS project published the two recordings in both MCAP and SQLite. We verified all 225 messages, including duplicate records, on topic, type, timestamp and payload bytes. We used the fixture package's [original interface files](https://github.com/ros2/test_interface_files/tree/25c270b34b9f88574c2bf00c0d143c6aa18963dc/msg) to determine which fields are part of a message. These are public test fixtures from [rosbag2_transport](https://github.com/ros2/rosbag2/tree/2bc9e9d41f8aa4dada72a4a974ecc388f75056cd/rosbag2_transport/test/resources).

| Decoder and playback order | Matched values | Demonstrably wrong | Incomplete |
| --- | ---: | ---: | ---: |
| Released, one shared factory, A then B | 150 | 50 | 25 |
| Released, one shared factory, B then A | 75 | 50 | 100 |
| Released, fresh factory per file, either order | 225 | 0 | 0 |
| Patched, shared or fresh factory, either order | 225 | 0 | 0 |

In A a local schema ID of 1 denotes Empty. In B it denotes Strings. A shared factory on the released decoder reused the prior file's meaning. The table describes returned Python values and decoding exceptions on real fixture payloads. It does not estimate field prevalence or operational impact.

## What happened in the blind run

The [protocol](protocol.md) froze the checker before we opened these recordings. The revision accounting for ROS severity constants still failed the embedded-schema comparison on every paired run, even with a fresh reader. It included a generated empty-structure placeholder in its expected application fields. With the patched decoder, 125 of 225 correct values received false alarms. The separately selected Iron registry lacked all three test-only types and returned UNKNOWN on every pair.

## What changed after scoring

The checker now captures the fields declared by the .msg source before generating a deserializer. An empty declaration has no application field. A declaration explicitly containing a field named structure_needs_at_least_one_member retains that field and its value. The checker also accepts explicitly supplied .msg files and records their hashes. The built-in Iron registry alone still leaves the test-only types UNKNOWN.

The post-discovery diagnosis uses untouched upstream interfaces, SQLite bytes, and a separate scorer that compares declared fields directly. It shares the rosbags CDR deserializer with the checker. Its counts agree with both the embedded-schema and external-interface modes in all 16 paired conditions. Both recording orders reuse the same 225 messages. The diagnosis is a replay of the blind failure. A newly observed downstream application revision remains untested.

Reproduce with `run.sh FIELD_WORK FROZEN_CHECKER OUTPUT` after the main field study. Use the registered checker at c8ee5ce and the proposed MCAP patch from that study. CI preserves both frozen and corrected results and compares individual conditions across the two architectures.
