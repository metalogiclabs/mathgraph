"""Candidate input-span witness generation, exposed Nyx development case.

The adapter, affine-completion rule and existing round-trip oracle are supplied.
No mutation or manually selected holdout is passed to the planner.
"""
import hashlib
import re
import subprocess
import time
from fractions import Fraction

FIELDS = tuple(f"{v}.{a}" for v in ("radius_km", "velocity_km_s") for a in "xyz")


def rank(rows):
    a = [list(map(Fraction, row)) for row in rows]
    if not a:
        return 0
    n = len(a[0])
    if any(len(row) != n for row in a):
        raise ValueError("ragged matrix")
    pivot = 0
    for col in range(n):
        k = next((k for k in range(pivot, len(a)) if a[k][col]), None)
        if k is None:
            continue
        a[pivot], a[k] = a[k], a[pivot]
        for k in range(pivot + 1, len(a)):
            f = a[k][col] / a[pivot][col]
            a[k] = [x - f*y for x, y in zip(a[k], a[pivot])]
        pivot += 1
        if pivot == len(a):
            break
    return pivot


def completion(points):
    p = [tuple(map(Fraction, row)) for row in points]
    if not p or not p[0] or any(len(row) != len(p[0]) for row in p):
        raise ValueError("nonempty equal-dimensional points required")
    n = len(p[0])
    diffs = [[x-y for x, y in zip(row, p[0])] for row in p[1:]]
    before = rank(diffs)
    axes = []
    for i in range(n):
        unit = [int(i == j) for j in range(n)]
        if rank(diffs + [unit]) > rank(diffs):
            diffs.append(unit)
            axes.append(i)
    return dict(dimension=n, rank_before=before, rank_after=rank(diffs), axes=axes)


def plan(source):
    # The caller authenticates the exact source blob before this narrow adapter.
    matches = re.findall(r"Orbit::new\(\s*([^()]*)\)", source)
    if len(matches) != 1:
        raise ValueError("unsupported constructor shape")
    args = [a.strip() for a in matches[0].split(",") if a.strip()]
    if len(args) != 8 or args[6:] != ["epoch", "frame"]:
        raise ValueError("unsupported constructor argument layout")
    if not all(re.fullmatch(r"[+-]?\d+(?:\.\d+)?", a) for a in args[:6]):
        raise ValueError("nonliteral coordinates")
    if "spacecraft(epoch, EARTH_J2000)" not in source or "spacecraft(epoch + 30.seconds(), second_frame)" not in source:
        raise ValueError("unsupported fixture state construction")
    points = [[Fraction(a) for a in args[:6]]] * 2
    result = completion(points)
    result.update(fixture=[str(x) for x in points[0]],
                  fixture_sha256=hashlib.sha256(source.encode()).hexdigest(),
                  method="exact-affine-span-completion-v1",
                  names=[f"mg_affine_{i}" for i in result["axes"]])
    return result


def render(p):
    tests = []
    for i in p["axes"]:
        field = FIELDS[i]
        name = f"mg_affine_{i}"
        tests.append(f'''
#[test]
fn {name}() {{
    let mut source = trajectory(EARTH_J2000);
    let a = source.states[0].orbit.{field};
    let b = source.states[1].orbit.{field};
    source.states[0].orbit.{field} += 1.0;
    source.states[1].orbit.{field} -= 1.0;
    assert_ne!(source.states[0].orbit.{field}, a);
    assert_ne!(source.states[1].orbit.{field}, b);
    let recovered = round_trip(&source, "{name}").expect("generated round trip");
    assert_eq!(recovered.states.len(), source.states.len());
    for (before, after) in source.states.iter().zip(recovered.states.iter()) {{
        assert_eq!(before.orbit.frame, after.orbit.frame);
        assert_eq!(before.orbit.radius_km, after.orbit.radius_km);
        assert_eq!(before.orbit.velocity_km_s, after.orbit.velocity_km_s);
    }}
}}
''')
    return "".join(tests)


def classify(names, stdout, returncode):
    rows = re.findall(r"^test (mg_affine_\d+) \.\.\. (ok|FAILED|ignored)$", stdout, re.M)
    if not names or len(rows) != len(names) or set(n for n, _ in rows) != set(names):
        return "UNKNOWN", dict(rows)
    if any(v == "ignored" for _, v in rows):
        return "UNKNOWN", dict(rows)
    failure = any(v == "FAILED" for _, v in rows)
    if returncode == 0 and not failure:
        return "PASS", dict(rows)
    if returncode == 101 and failure:
        return "FAIL", dict(rows)
    return "UNKNOWN", dict(rows)


def measure(root, output, demo, p):
    command = ["cargo", "test", "--locked", "--manifest-path",
               str(root / ".mathgraph/native/Cargo.toml"), "--test",
               "parquet_frame_fidelity", "mg_affine_", "--", "--test-threads=1"]
    started = time.monotonic()
    try:
        run = subprocess.run(command, cwd=output, capture_output=True, text=True, timeout=1600)
        status, cases = classify(p["names"], run.stdout, run.returncode)
        result = dict(status=status, cases=cases, returncode=run.returncode,
                      stdout=run.stdout, stderr=run.stderr)
    except (OSError, subprocess.TimeoutExpired) as exc:
        result = dict(status="UNKNOWN", error=str(exc), cases={})
    result.update(command=command, seconds=time.monotonic()-started,
                  source_commit=demo.git(root, "rev-parse", "HEAD"),
                  fixture_sha256=hashlib.sha256((root / demo.TEST).read_bytes()).hexdigest(),
                  exporter_sha256=hashlib.sha256((root / demo.EXPORTER).read_bytes()).hexdigest(),
                  lock_sha256=hashlib.sha256((root / ".mathgraph/native/Cargo.lock").read_bytes()).hexdigest())
    return result
