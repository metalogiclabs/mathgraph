"""Offline verifier against an independently obtained source projection."""
import hashlib
import json
import re
import struct
import sys

SCOPES = {
    "ArduPilot/EKF1": ["ordinal", "TimeMS [ms]", "VN [m/s]", "VE [m/s]", "validity [not recorded in projection]"],
    "PX4/vehicle_local_position/0": ["ordinal", "timestamp [us]", "vx [m/s]", "vy [m/s]", "v_xy_valid [bool]"],
    "synthetic": ["ordinal", "time", "value1", "value2", "validity"],
}
COMPLETE, PARTIAL, INVALID, UNKNOWN = "VERIFIED_COMPLETE", "VERIFIED_PARTIAL", "INVALID", "UNKNOWN"

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def bits(value):
    # Exact binary64 representation of the native decoder's numerical value.
    return struct.pack(">d", float(value)).hex()

def row_ok(row):
    return (type(row) is list and len(row) == 5
            and type(row[0]) is int and type(row[1]) is int
            and all(type(v) is str and re.fullmatch("[0-9a-f]{16}", v) for v in row[2:4])
            and (row[4] is None or type(row[4]) is bool))

def load_snapshot(scope, source, rows):
    if scope not in SCOPES or type(source) is not str or not re.fullmatch("[0-9a-f]{64}", source):
        raise ValueError("unknown scope or source SHA-256")
    if type(rows) is not list or not all(row_ok(r) and r[0] == i for i, r in enumerate(rows)):
        raise ValueError("invalid source projection")
    if scope == "ArduPilot/EKF1" and any(r[4] is not None for r in rows):
        raise ValueError("scope has no recorded per-row validity flag")
    if scope == "PX4/vehicle_local_position/0" and any(type(r[4]) is not bool for r in rows):
        raise ValueError("scope requires recorded validity flag")
    manifest = dict(version=1, scope=scope, fields=SCOPES[scope],
                    source_sha256=source, source_count=len(rows))
    digest = hashlib.sha256(canonical([manifest, rows])).hexdigest()
    return dict(manifest={**manifest, "projection_sha256": digest}, rows=rows)

def response(snapshot, rows, view, page_size):
    if type(page_size) is not int or page_size < 1:
        raise ValueError("invalid page size")
    return dict(manifest=snapshot["manifest"], view=view,
                pages=[rows[i:i+page_size] for i in range(0, len(rows), page_size)])

def verify(trusted, received):
    if trusted is None:
        return UNKNOWN
    if type(received) is not dict or set(received) != {"manifest", "view", "pages"}:
        return INVALID
    try:
        if canonical(received["manifest"]) != canonical(trusted["manifest"]):
            return INVALID
    except (TypeError, ValueError):
        return INVALID
    view, pages = received["view"], received["pages"]
    if view not in ("complete", "partial") or type(pages) is not list or any(type(p) is not list for p in pages):
        return INVALID
    source = trusted["rows"]
    count = sum(map(len, pages))
    if (view == "complete" and count != len(source)) or (view == "partial" and count >= len(source)):
        return INVALID
    prev = -1
    for page in pages:
        for row in page:
            if not row_ok(row):
                return INVALID
            i = row[0]
            if not prev < i < len(source):
                return INVALID
            if row != source[i] or type(row[4]) is not type(source[i][4]):
                return INVALID
            prev = i
    return COMPLETE if view == "complete" else PARTIAL

def read_json(path):
    def unique_pairs(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError("duplicate JSON key")
            obj[k] = v
        return obj
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique_pairs)

def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python evidence_contract.py TRUSTED_EXPORT.json RESPONSE.json (or - for unknown reference)")
    try:
        raw = None if sys.argv[1] == "-" else read_json(sys.argv[1])
        trusted = None if raw is None else load_snapshot(raw["scope"], raw["source_sha256"], raw["rows"])
        verdict = verify(trusted, read_json(sys.argv[2]))
    except (ValueError, OSError, TypeError, KeyError):
        verdict = INVALID
    print(verdict)
    return {COMPLETE: 0, PARTIAL: 0, INVALID: 1, UNKNOWN: 2}[verdict]

if __name__ == "__main__":
    sys.exit(main())
