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
from rosbags.typesys import Stores, TypesysError, get_types_from_msg, get_typestore


def typename(name):
    parts = name.split("/")
    if len(parts) == 2:
        return parts[0] + "/msg/" + parts[1]
    return name


def canonical(obj, declared_fields=None):
    if is_dataclass(obj) and hasattr(obj, "__msgtype__"):
        return {
            "$type": typename(obj.__msgtype__),
            **{
                name: canonical(getattr(obj, name), declared_fields)
                for name in declared_fields[obj.__msgtype__]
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
        return [canonical(x, declared_fields) for x in obj]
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


def field_names(parsed):
    return {
        name: tuple(field for field, _ in layout)
        for name, (_, layout) in parsed.items()
    }


def custom_reference(specs):
    store = get_typestore(Stores.EMPTY)
    fields = field_names(store.fielddefs)
    definitions, hashes = {}, {}
    for spec in specs:
        name, delim, filename = spec.partition("=")
        if (
            not delim
            or not filename
            or len(name.split("/")) != 3
            or name.split("/")[1] != "msg"
        ):
            raise ValueError("expected PACKAGE/msg/Type=path/to/Type.msg")
        data = Path(filename).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if name in hashes and hashes[name] != digest:
            raise ValueError(f"conflicting definitions for {name}")
        hashes[name] = digest
        parsed = get_types_from_msg(data.decode(), name)
        for key, entry in parsed.items():
            if key in definitions and definitions[key] != entry:
                raise ValueError(f"conflicting definitions for {key}")
            definitions[key] = entry
        fields.update(field_names(parsed))
    store.register(definitions)
    return store, fields, hashes


def inspect(paths, scope="shared", reference_store="embedded", reference_msgs=()):
    runtime = runtime_identity()
    factory = DecoderFactory()
    registry = (
        None
        if reference_store == "embedded"
        else get_typestore(Stores(reference_store))
    )
    reference_digests = {}
    custom = None
    reference_error = None
    if reference_msgs:
        try:
            if registry is not None:
                raise ValueError(
                    "select either a named registry or explicit definitions"
                )
            custom, custom_fields, reference_digests = custom_reference(reference_msgs)
        except (OSError, ValueError, UnicodeError, TypesysError) as error:
            reference_error = str(error)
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
                        if reference_error is not None:
                            raise ValueError(reference_error)
                        if custom is not None:
                            oracle, declared = custom, custom_fields
                        else:
                            key = name if registry is not None else schema_key
                            if key not in references:
                                if registry is not None:
                                    oracle = registry
                                    msg, _ = registry.generate_msgdef(
                                        name, ros_version=2
                                    )
                                    reference_digests[name] = hashlib.sha256(
                                        msg.encode()
                                    ).hexdigest()
                                else:
                                    oracle = get_typestore(Stores.EMPTY)
                                    msg = definition.decode("utf-8")
                                parsed = get_types_from_msg(msg, name)
                                declared = field_names(oracle.fielddefs)
                                declared.update(field_names(parsed))
                                if registry is None:
                                    oracle.register(parsed)
                                references[key] = (oracle, declared)
                            oracle, declared = references[key]
                        wanted = canonical(
                            oracle.deserialize_cdr(raw.data, name), declared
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
        "reference_store": "explicit_msg_files" if reference_msgs else reference_store,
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
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument(
        "--reference-store",
        default="embedded",
        choices=["embedded", *(s.value for s in Stores if s.value.startswith("ros2_"))],
        help="Compare to the recording definition (default) or an explicitly selected ROS 2 distribution",
    )
    sources.add_argument(
        "--reference-msg",
        action="append",
        default=[],
        metavar="TYPE=FILE",
        help="Use a local .msg definition as the reference; repeat for additional types and dependencies",
    )
    args = parser.parse_args()
    if len(args.recordings) < 2:
        parser.error("at least two recordings are required")
    receipt = inspect(
        args.recordings, args.factory_scope, args.reference_store, args.reference_msg
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    sys.exit({"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[receipt["status"]])
