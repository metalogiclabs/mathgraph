"""Qualify a frozen offline evidence contract on native public-log decoders."""
from collections import Counter
from copy import deepcopy
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from pymavlink import mavutil
from pyulog import ULog
from qualify import acquire, SOURCES
from evidence_contract import (bits, canonical, load_snapshot, response,
    verify, COMPLETE, PARTIAL, INVALID, UNKNOWN)

def ardu(path):
    log = mavutil.mavlink_connection(str(path))
    rows = []
    while (msg := log.recv_match(type="EKF1")) is not None:
        d = msg.to_dict()
        rows.append([len(rows), int(d["TimeMS"]), bits(d["VN"]), bits(d["VE"]), None])
    return rows

def px(path):
    d = ULog(str(path)).get_dataset("vehicle_local_position", 0).data
    return [[i, int(t), bits(n), bits(e), bool(v)]
            for i, (t,n,e,v) in enumerate(zip(
                d["timestamp"], d["vx"], d["vy"], d["v_xy_valid"], strict=True))]

def independent_oracle(snapshot, packet):
    """Compare canonical row sequences and independent subsequence membership."""
    if snapshot is None:
        return UNKNOWN
    try:
        if set(packet) != {"manifest", "view", "pages"}:
            return INVALID
        if canonical(packet["manifest"]) != canonical(snapshot["manifest"]):
            return INVALID
        if not isinstance(packet["pages"], list) or any(not isinstance(p, list) for p in packet["pages"]):
            return INVALID
        actual = [canonical(row) for page in packet["pages"] for row in page]
        required = [canonical(row) for row in snapshot["rows"]]
        if packet["view"] == "complete":
            return COMPLETE if actual == required else INVALID
        if packet["view"] == "partial":
            chosen = set(actual)
            return PARTIAL if len(actual) < len(required) and actual == [r for r in required if r in chosen] else INVALID
    except (TypeError, ValueError, KeyError):
        pass
    return INVALID

def qualify(scope, source, rows):
    s = load_snapshot(scope, source, rows)
    n = len(rows)
    scored = Counter()
    oracle_scored = 0
    def check(name, expected, packet, ref=s, oracle=False):
        nonlocal oracle_scored
        got = verify(ref, packet)
        assert got == expected, (scope, name, expected, got)
        if oracle:
            other = independent_oracle(ref, packet)
            assert got == other, (scope, name, got, other)
            oracle_scored += 1
        scored[name] += 1

    for k in (1, 2, 17, 100, 128, 256, max(1, n)):
        check("complete_page_partition", COMPLETE, response(s, rows, "complete", k), oracle=True)
    check("missing_reference", UNKNOWN, response(s, rows, "complete", 100), None, oracle=True)
    for key, changed in (
        ("source_count", n+1), ("fields", ["different scope"]),
        ("projection_sha256", "f"*64), ("source_sha256", "e"*64)):
        bad = deepcopy(response(s, rows, "complete", 100))
        bad["manifest"][key] = changed
        check("changed_"+key, INVALID, bad, oracle=True)
    check("complete_as_partial", INVALID, response(s, rows, "partial", 100), oracle=True)
    if n:
        check("declared_empty_partial", PARTIAL, response(s, [], "partial", 100), oracle=True)
        check("undeclared_empty_partial", INVALID, response(s, [], "complete", 100), oracle=True)
    if n > 100:
        kept = [rows[i*(n-1)//99] for i in range(100)]
        check("100_point_declared_partial", PARTIAL, response(s, kept, "partial", 17), oracle=True)
        check("100_point_claimed_complete", INVALID, response(s, kept, "complete", 17), oracle=True)
    if n > 1:
        for i, row in enumerate(rows):
            check("single_omission_claimed_complete", INVALID,
                  response(s, rows[:i] + rows[i+1:], "complete", max(1,n)))
            check("one_row_partial", PARTIAL, response(s, [row], "partial", 1))
            check("duplicate_row", INVALID, response(s, [row,row], "partial", 1))
            check("omitted_field", INVALID, response(s, [row[:-1]], "partial", 1))
            changed = row.copy()
            changed[4] = True if row[4] is not True else False
            check("changed_validity", INVALID, response(s, [changed], "partial", 1))
            changed = row.copy()
            changed[2] = ("1" if row[2][0] == "0" else "0") + row[2][1:]
            check("changed_value", INVALID, response(s, [changed], "partial", 1))
            changed = row.copy()
            changed[1] += 1
            check("changed_timestamp", INVALID, response(s, [changed], "partial", 1))
        for i in (0, n//2, n-1):
            omitted = rows[:i] + rows[i+1:]
            check("declared_omission", PARTIAL, response(s, omitted, "partial", 100), oracle=True)
            check("oracle_omission", INVALID, response(s, omitted, "complete", 100), oracle=True)
            check("oracle_valid_partial", PARTIAL, response(s, [rows[i]], "partial", 100), oracle=True)
            changed = rows[i].copy()
            changed[4] = True if changed[4] is not True else False
            check("oracle_validity_change", INVALID, response(s, [changed], "partial", 100), oracle=True)
        check("reordered_pages", INVALID, response(s, [rows[1],rows[0]], "partial", 1), oracle=True)
        duplicate = rows.copy()
        duplicate[1] = duplicate[0]
        check("same_count_duplicate", INVALID, response(s, duplicate, "complete", 100), oracle=True)

    return dict(scope=scope, source_sha256=source, raw_rows=n,
                validity=dict(unknown=sum(r[4] is None for r in rows),
                              invalid=sum(r[4] is False for r in rows),
                              valid=sum(r[4] is True for r in rows)),
                comparisons=sum(scored.values()), independent_oracle=oracle_scored,
                cases=dict(scored), incorrect=0)

def main():
    with TemporaryDirectory() as d:
        a, b = [acquire(d, s) for s in SOURCES]
        results = [qualify(scope, hashlib.sha256(path.read_bytes()).hexdigest(), decode(path))
                   for scope, path, decode in (
                       ("ArduPilot/EKF1", a, ardu),
                       ("PX4/vehicle_local_position/0", b, px))]
    assert [r["raw_rows"] for r in results] == [2383, 2037], results
    synthetic = [
        qualify("synthetic", "0"*64, []),
        qualify("synthetic", "0"*64, [[0, 0, bits(0), bits(0), None]]),
        qualify("synthetic", "0"*64, [
            [0, 0, bits(0), bits(-0.0), None],
            [1, 0, bits(0), bits(-0.0), False],
            [2, 0, bits(0), bits(-0.0), True],
            [3, 0, bits(0), bits(-0.0), True]])]
    output = dict(boundary="native decoded field projection; not full flight or production API",
                  libraries={p:version(p) for p in ("pymavlink", "pyulog")},
                  results=results, synthetic=synthetic,
                  total_comparisons=sum(r["comparisons"] for r in results + synthetic),
                  total_oracle=sum(r["independent_oracle"] for r in results + synthetic))
    print(json.dumps(output, sort_keys=True))
    out = Path("flight-contract-results")
    out.mkdir(exist_ok=True)
    (out/"qualification.json").write_text(json.dumps(output, indent=2))

if __name__ == "__main__":
    main()
