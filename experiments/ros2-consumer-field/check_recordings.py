"""Check ROS 2 MCAP decoding across files against independently decoded CDR values."""

import argparse
import hashlib
import json
import math
import platform
import sys
from dataclasses import is_dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory
from rosbags.typesys import Stores, get_types_from_msg, get_typestore


def typename(name):
    parts = name.split("/")
    if len(parts) == 2:
        return parts[0] + "/msg/" + parts[1]
    return name


def canonical(obj, store=None):
    if is_dataclass(obj) and hasattr(obj, "__msgtype__"):
        return {
            "$type": typename(obj.__msgtype__),
            **{
                name: canonical(getattr(obj, name), store)
                for name, _ in store.fielddefs[obj.__msgtype__][1]
            },
        }
    if hasattr(obj, "_type") and hasattr(obj, "__slots__"):
        return {
            "$type": typename(obj._type),
            **{name: canonical(getattr(obj, name)) for name in obj.__slots__},
        }
    if isinstance(obj, np.generic):
        return canonical(obj.item())
    if isinstance(obj, (list, tuple, bytes, bytearray, np.ndarray)):
        return [canonical(x, store) for x in obj]
    if isinstance(obj, float) and not math.isfinite(obj):
        return {"$float": str(obj)}
    if isinstance(obj, (str, int, float, bool)):
        return obj
    raise ValueError("unsupported decoded field type " + type(obj).__name__)


def difference(expected, observed, path="$"):
    if isinstance(expected, dict) and isinstance(observed, dict):
        if expected.get("$type") != observed.get("$type"):
            return path + ".$type", expected.get("$type"), observed.get("$type")
        for key in sorted(expected.keys() & observed.keys()):
            found = difference(expected[key], observed[key], path + "." + key)
            if found:
                return found
        if expected.keys() != observed.keys():
            return path + ".fields", sorted(expected), sorted(observed)
        return None
    if isinstance(expected, list) and isinstance(observed, list):
        if len(expected) != len(observed):
            return path + ".length", len(expected), len(observed)
        for i, (left, right) in enumerate(zip(expected, observed)):
            found = difference(left, right, f"{path}[{i}]")
            if found:
                return found
        return None
    if type(expected) is type(observed):
        if isinstance(expected, float) and expected.hex() == observed.hex():
            return None
        if not isinstance(expected, float) and expected == observed:
            return None
    return path, expected, observed


def add_parts(hasher, parts):
    for part in parts:
        hasher.update(len(part).to_bytes(8, "big"))
        hasher.update(part)


def runtime_identity():
    modules = (
        "mcap.reader",
        "mcap_ros2.decoder",
        "mcap_ros2._dynamic",
        "rosbags.typesys",
    )
    measured = {
        name: hashlib.sha256(Path(sys.modules[name].__file__).read_bytes()).hexdigest()
        for name in modules
    }
    return {
        "python": platform.python_version(),
        "architecture": platform.machine(),
        "distributions": {
            name: version(name) for name in ("mcap", "mcap-ros2-support", "rosbags")
        },
        "selected_module_sha256": measured,
        "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }


def inspect(paths, scope="shared", reference_store="embedded"):
    runtime = runtime_identity()
    factory = DecoderFactory()
    registry = (
        None
        if reference_store == "embedded"
        else get_typestore(Stores(reference_store))
    )
    reference_digests = {}
    references = {}
    schema_marks = {}
    summaries = []
    examples = []
    mismatch_count = unknown_count = 0
    for index, path in enumerate(paths):
        measures = hashlib.sha256()
        count = matched = 0
        file_errors = []
        if scope == "file":
            factory = DecoderFactory()
        try:
            with path.open("rb") as inp:
                for schema, ch, raw in make_reader(inp).iter_messages(
                    log_time_order=True
                ):
                    count += 1
                    definition = schema.data if schema else b""
                    type_name = schema.name if schema else ""
                    encoding = schema.encoding if schema else ""
                    schema_key = (type_name, encoding, definition)
                    if schema_key not in schema_marks:
                        schema_marks[schema_key] = hashlib.sha256(definition).digest()
                    header = [
                        raw.log_time,
                        raw.publish_time,
                        raw.sequence,
                        ch.id,
                        ch.topic,
                        ch.message_encoding,
                        schema.id if schema else None,
                        type_name,
                        encoding,
                    ]
                    add_parts(
                        measures,
                        [
                            json.dumps(header, separators=(",", ":")).encode(),
                            schema_marks[schema_key],
                            raw.data,
                        ],
                    )
                    try:
                        if (
                            not schema
                            or schema.encoding != "ros2msg"
                            or ch.message_encoding != "cdr"
                        ):
                            raise ValueError(
                                "a ROS 2 message definition and CDR encoding are required"
                            )
                        name = typename(type_name)
                        if registry is not None:
                            oracle = registry
                            if name not in reference_digests:
                                definition_text, _ = registry.generate_msgdef(
                                    name, ros_version=2
                                )
                                reference_digests[name] = hashlib.sha256(
                                    definition_text.encode()
                                ).hexdigest()
                        elif schema_key not in references:
                            oracle = get_typestore(Stores.EMPTY)
                            oracle.register(
                                get_types_from_msg(
                                    definition.decode("utf-8"), typename(type_name)
                                )
                            )
                            references[schema_key] = oracle
                        else:
                            oracle = references[schema_key]
                        wanted = canonical(
                            oracle.deserialize_cdr(raw.data, name), oracle
                        )
                        decode = factory.decoder_for(ch.message_encoding, schema)
                        if decode is None:
                            raise ValueError("native factory did not provide a decoder")
                        actual = canonical(decode(raw.data))
                        diff = difference(wanted, actual)
                    except Exception as error:  # noqa: BLE001 - decoder plugins report unsupported input through diverse exceptions.
                        unknown_count += 1
                        if len(file_errors) < 3:
                            file_errors.append(
                                f"message {count}: {type(error).__name__}: {str(error)[:180]}"
                            )
                        continue
                    if diff is None:
                        matched += 1
                    else:
                        mismatch_count += 1
                        if len(examples) < 8:
                            examples.append(
                                {
                                    "file_index": index,
                                    "message": count,
                                    "topic": ch.topic,
                                    "log_time_ns": raw.log_time,
                                    "schema": type_name,
                                    "schema_id": schema.id,
                                    "schema_definition_sha256": schema_marks[
                                        schema_key
                                    ].hex(),
                                    "payload_sha256": hashlib.sha256(
                                        raw.data
                                    ).hexdigest(),
                                    "field": diff[0],
                                    "expected": diff[1],
                                    "observed": diff[2],
                                }
                            )
            if not count:
                raise ValueError("recording contains no messages")
        except Exception as error:  # noqa: BLE001 - decoder plugins report unsupported input through diverse exceptions.
            unknown_count += 1
            file_errors.append(type(error).__name__ + ": " + str(error)[:200])
        summaries.append(
            {
                "file": str(path),
                "messages": count,
                "matched": matched,
                "consumed_records_sha256": measures.hexdigest(),
                "diagnostics": file_errors,
            }
        )
    verdict = "FAIL" if mismatch_count else "UNKNOWN" if unknown_count else "PASS"
    stable_runtime = runtime == runtime_identity()
    if not stable_runtime:
        verdict = "UNKNOWN"
    return {
        "status": verdict,
        "measured_runtime_stable": stable_runtime,
        "factory_scope": scope,
        "reference_store": reference_store,
        "registry_definitions_sha256": reference_digests,
        "files": summaries,
        "mismatches": mismatch_count,
        "unknown_observations_or_files": unknown_count,
        "first_mismatches": examples,
        "runtime": runtime,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "recordings",
        type=Path,
        nargs="+",
        help="Two or more recordings, in the order the consumer reads them",
    )
    parser.add_argument(
        "--factory-scope",
        choices=["shared", "file"],
        default="shared",
        help="Use 'file' as the isolated-reader control",
    )
    parser.add_argument(
        "--reference-store",
        default="embedded",
        choices=["embedded", *(s.value for s in Stores if s.value.startswith("ros2_"))],
        help="Compare to the recording definition (default) or an explicitly selected ROS 2 distribution",
    )
    args = parser.parse_args()
    if len(args.recordings) < 2:
        parser.error("at least two recordings are required")
    receipt = inspect(args.recordings, args.factory_scope, args.reference_store)
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    sys.exit({"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[receipt["status"]])
