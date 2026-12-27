# MathGraph Flight Evidence — frozen native-library adapters and arithmetic
# Save as replay.py. Python 3.10+: pip install pymavlink pyulog
# Run: python replay.py
# Public inputs downloaded locally, no upload, no vehicle access.
from pathlib import Path
from urllib.request import urlretrieve
import hashlib, math, bisect, tempfile
from pymavlink import mavutil
from pyulog import ULog

SOURCES = [
    ("log171.bin", "https://raw.githubusercontent.com/dronekit/dronekit-la-testdata/master/log171.bin", "e154767fed7c3fc7a3903becf35918c887364ed3"),
    ("example_flight_log.ulg", "https://raw.githubusercontent.com/BWSI-UAV/laboratory/master/flight_log_analysis/example_flight_log.ulg", "693bb93a88299e3cc91eec4c3116843aee3c87c5"),
]

def acquire(directory, source):
    filename, url, expected = source
    path = Path(directory) / filename
    urlretrieve(url, path)
    raw = path.read_bytes()
    digest = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if digest != expected:
        raise ValueError(f"Source changed: {filename}: {digest}")
    return path

def yaw(q):
    w, x, y, z = map(float, q)
    if not all(map(math.isfinite, (w, x, y, z))) or math.hypot(w, x, y, z) == 0:
        return math.nan
    return math.degrees(math.atan2(2*(w*z+x*y), w*w+x*x-y*y-z*z))

def circular(ref, meas):
    return abs((meas-ref+180) % 360 - 180)

def independent_oracle(ref, meas):
    r, m = math.radians(ref), math.radians(meas)
    ux, uy, vx, vy = math.cos(r), math.sin(r), math.cos(m), math.sin(m)
    return math.degrees(math.atan2(abs(ux*vy-uy*vx), ux*vx+uy*vy))

def audit(rows):
    hits, max_delta = [], 0.0
    for t, ref, meas in rows:
        c = circular(ref, meas)
        o = independent_oracle(ref, meas)
        max_delta = max(max_delta, abs(c-o))
        assert abs(c-o) <= 1e-8
        for a in (-360, 0, 360):
            for b in (-360, 0, 360):
                assert abs(circular(ref+a, meas+b)-o) <= 1e-8
        linear = abs(meas-ref)
        if linear > 180:
            hits.append((t, ref, meas, linear, c))
    return len(rows), len(hits), max_delta, hits

def ardupilot(path):
    log = mavutil.mavlink_connection(str(path))
    rows = []
    while True:
        msg = log.recv_match(type="ATT")
        if msg is None:
            break
        d = msg.to_dict()
        ref, meas = float(d["DesYaw"]), float(d["Yaw"])
        if math.isfinite(ref) and math.isfinite(meas):
            rows.append((int(d["TimeMS"])*1000, ref, meas))
    return rows

def px4(path):
    log = ULog(str(path))
    att = log.get_dataset("vehicle_attitude", 0).data
    sp = log.get_dataset("vehicle_attitude_setpoint", 0).data
    st = list(map(int, sp["timestamp"]))
    at = list(map(int, att["timestamp"]))
    assert st == sorted(st) and at == sorted(at)
    valid = sp.get("q_d_valid")
    rows = []
    for i, t in enumerate(at):
        j = bisect.bisect_right(st, t) - 1
        if j < 0 or t - st[j] > 100000 or (valid is not None and not valid[j]):
            continue
        ref = yaw([sp[f"q_d[{n}]"][j] for n in range(4)])
        meas = yaw([att[f"q[{n}]"][i] for n in range(4)])
        if math.isfinite(ref) and math.isfinite(meas):
            rows.append((t, ref, meas))
    return rows, len(at)-len(rows)

import json
from importlib.metadata import version

def main():
    expected = json.loads(Path(__file__).with_name("receipt.json").read_text())
    with tempfile.TemporaryDirectory() as temp:
        a, b = [acquire(temp, s) for s in SOURCES]
        ar_rows = ardupilot(a)
        px_rows, excluded = px4(b)
        ar, px = audit(ar_rows), audit(px_rows)
        assert ar[:2] == (2383, 1), ar[:2]
        assert px[:2] == (6317, 6), px[:2]
        assert excluded == 274, excluded
        # Independent timestamp index for every demo witness and control.
        by_stack = {
            "ArduPilot": {t: (ref, meas) for t, ref, meas in ar_rows},
            "PX4": {t: (ref, meas) for t, ref, meas in px_rows},
        }
        sp = ULog(str(b)).get_dataset("vehicle_attitude_setpoint", 0).data
        times = list(map(int, sp["timestamp"]))
        native = []
        for case in expected["witnessesAndControls"]:
            stack, t = case["stack"], round(case["seconds"] * 1_000_000)
            ref, meas = by_stack[stack][t]
            diff = abs(ref - meas)
            angle = independent_oracle(ref, meas)
            assert abs(ref-case["ref"]) < 1e-8, (stack,t,ref,case["ref"])
            assert abs(meas-case["meas"]) < 1e-8, (stack,t,meas,case["meas"])
            assert (diff > 180) == (case["kind"] == "Witness")
            if stack == "PX4":
                j = bisect.bisect_right(times, t) - 1
                age = (t - times[j]) / 1000
                assert abs(age-case["age"]) < 1e-8
            else:
                age = None
                assert case["age"] is None
            native.append(dict(case,ref=ref,meas=meas,age=age,linear=diff,circular=angle))
        result = {
            "scope": "Public archived data; numerical claim, not physical heading truth or safety",
            "versions": {name: version(name) for name in ("pymavlink","pyulog","playwright")},
            "sources": [{"filename":f,"raw_url":u,"git_blob_sha":s} for f,u,s in SOURCES],
            "ArduPilot": {"pairs":ar[0],"witnesses":ar[1],"max_oracle_delta_deg":ar[2],"hits":ar[3]},
            "PX4": {"pairs":px[0],"witnesses":px[1],"max_oracle_delta_deg":px[2],"hits":px[3],"excluded":excluded},
            "pairs_total": ar[0]+px[0],
            "metamorphic_checks": 9*(ar[0]+px[0]),
            "witnesses_and_controls": native,
            "native_fixture_library_panel_run": False,
        }
        out=Path("flight-evidence-results"); out.mkdir(exist_ok=True)
        (out/"native.json").write_text(json.dumps(result,indent=2))
        print(json.dumps(result,indent=2),flush=True)
        print("PASS_NATIVE: 8700 pairs; 7 witnesses; 78300 shifted checks; 9 exact demo records",flush=True)

if __name__ == "__main__":
    main()
