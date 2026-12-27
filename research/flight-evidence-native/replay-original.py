# MathGraph Flight Evidence — native-library follow-up replay (not yet run)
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

with tempfile.TemporaryDirectory() as temp:
    a, b = [acquire(temp, s) for s in SOURCES]
    ar = audit(ardupilot(a))
    pxrows, excluded = px4(b)
    px = audit(pxrows)
    print("ArduPilot:", ar)
    print("PX4:", px, "excluded:", excluded)
    assert ar[:2] == (2383, 1)
    assert px[:2] == (6317, 6)
    assert excluded == 274
    print("PASS: exact expected pair/witness counts and independent oracle.")
