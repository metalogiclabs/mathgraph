"""Compare three real gates on the same observations, then repeat with matched caching."""

import argparse
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import time
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

from field_check import CONSUMER, PINS, READER, SUPPLIER
from prepare import prepare

HERE = Path(__file__).resolve().parent
LAB_PIN = "c2e558a297b611c2fe43e12ccbe034416e25e599"
CORE_PIN = "1b6df5bd5659e2deaa679b8354b68f324af3da9c"
WHEELS = {
    "mcap-1.7.0-py3-none-any.whl": (
        "mcap",
        "mcap",
        "472c93a96511a24342b1b6c70fe3021a555de27c1d91ecfd3c6a2e2fb9ba37b3",
    ),
    "mcap_ros2_support-0.7.0-py3-none-any.whl": (
        "mcap-ros2-support",
        "mcap_ros2",
        "865841fcd3af182f87a4ba94c274e027beced069c42134760e6fd1fec2e6268a",
    ),
}
IDS = {SUPPLIER: "SPEC-FILE-SCHEMA", CONSUMER: "SPEC-CONSUMER-VALUES"}
ARMS = ["ordinary", "apatch", "mathgraph"]
# Baseline and integration controls from the previous study, plus a separate labeled
# intervention on the outer consumer. Two verdicts per event, in IDS order.
EVENTS = [
    ("enrolled", "PASS", "PASS"),
    ("unrelated", "PASS", "PASS"),
    ("released-dependency", "FAIL", "FAIL"),
    ("unchanged-failure", "FAIL", "FAIL"),
    ("restore-dependency", "PASS", "PASS"),
    ("consumer-axis-swap", "PASS", "FAIL"),
    ("withdraw-consumer-witness", "PASS", "UNKNOWN"),
    ("restore-consumer-witness", "PASS", "FAIL"),
    ("restore-consumer", "PASS", "PASS"),
    ("withdraw-supplier-witness", "UNKNOWN", "PASS"),
    ("restore-supplier-witness", "PASS", "PASS"),
]
STATUSES = {0: "PASS", 1: "FAIL", 2: "UNKNOWN"}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def cli(args, root, env=None):
    return subprocess.run(
        args,
        cwd=root,
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=180,
    )


def required(result):
    if result.returncode:
        raise RuntimeError(result.stdout[-800:] + " " + result.stderr[-900:])
    return result.stdout


def run(args):
    root, control = args.work.resolve(), args.out.resolve()
    root.mkdir(parents=True)
    control.mkdir(parents=True)
    kit = root / ".mathgraph"
    os.environ.update(
        PYTHONDONTWRITEBYTECODE="1",
        PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
    )
    setup_start = time.monotonic()
    release = prepare(kit, args.bags)
    save(control / "release-oracle.json", release)
    for name, repo, pin, package in [
        ("lab", args.lab, LAB_PIN, "robo_orchard_lab"),
        ("core", args.core, CORE_PIN, "robo_orchard_core"),
    ]:
        assert required(cli(["git", "rev-parse", "HEAD"], repo)).strip() == pin
        # Export committed sources, independent of untracked, modified or generated checkout files.
        contents = subprocess.check_output(
            ["git", "archive", "HEAD", package], cwd=repo
        )
        with tarfile.open(fileobj=io.BytesIO(contents)) as archive:
            archive.extractall(root / name, filter="data")
    for filename, (dirname, package, mark) in WHEELS.items():
        wheel = args.wheels / filename
        assert hashlib.sha256(wheel.read_bytes()).hexdigest() == mark, filename
        with ZipFile(wheel) as z:
            for name in z.namelist():
                if name.startswith(package + "/") and name.endswith(".py"):
                    p = root / "python" / dirname / name
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(z.read(name))
    decoder = root / "python/mcap-ros2-support/mcap_ros2/decoder.py"
    faulty = decoder.read_bytes()
    required(cli(["git", "apply", str(HERE / "decoder.patch")], root))
    repaired = decoder.read_bytes()
    reader = root / "lab" / READER
    original = reader.read_text()
    marker = "            yield McapDecodedMessageTuple("
    assert original.count(marker) == 1
    swapped = original.replace(
        marker,
        '            if getattr(decoded_message, "_type", None) == "geometry_msgs/Twist":\n'
        "                velocity = decoded_message.linear\n"
        "                velocity.x, velocity.y = velocity.y, velocity.x\n" + marker,
    )
    save(
        kit / "runtime.json",
        {
            "python": sys.version,
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "packages": {
                n: version(n)
                for n in [
                    "mathgraph",
                    "mcap",
                    "mcap-ros2-support",
                    "rosbags",
                    "foxglove-sdk",
                    "numpy",
                    "pydantic",
                    "zstandard",
                    "lz4",
                ]
            },
        },
    )
    shutil.copyfile(kit / "runtime.json", control / "runtime.json")
    for name, mark in PINS.items():
        assert hashlib.sha256((kit / name).read_bytes()).hexdigest() == mark
    # Keep an independent observer available to the experiment's adjudicator when
    # the enrolled copy is withdrawn. It never participates in an arm's verdict.
    private = control / "adjudicator"
    shutil.copytree(kit, private)
    wrapper = control / "checker"
    wrapper.write_text(
        "#!" + sys.executable + "\n" + (HERE / "field_check.py").read_text()
    )
    wrapper.chmod(0o755)
    setup_seconds = {"common": round(time.monotonic() - setup_start, 4)}
    required(cli(["git", "init", "-q"], root))
    os.environ.update(
        FIELD_CONTROL=str(control),
        FIELD_ARM="setup",
        FIELD_PHASE="setup",
        FIELD_POLICY="fresh",
    )

    def rel(path):
        return path.relative_to(root).as_posix()

    refs = [rel(p) for p in sorted((root / "python").rglob("*.py"))]
    common = refs + [".mathgraph/field_check.py", ".mathgraph/runtime.json"]
    routes = {
        SUPPLIER: common
        + [".mathgraph/witness.py", ".mathgraph/casebook.json"]
        + [rel(p) for p in sorted((kit / "fixtures").glob("*.mcap"))],
        CONSUMER: common
        + [
            ".mathgraph/downstream_check.py",
            ".mathgraph/oracle.json",
            ".mathgraph/release_check.py",
        ]
        + [rel(p) for p in sorted((kit / "independent").rglob("*.mcap"))]
        + [
            rel(p)
            for base in [root / "lab", root / "core"]
            for p in sorted(base.rglob("*.py"))
        ],
    }
    save(
        kit / "claim-dependencies.json",
        {
            "version": 1,
            "claims": {
                SUPPLIER: "Each MCAP recording uses its declared schema.",
                CONSUMER: "Both downstream reader lifetimes return the independent decoded values.",
            },
            "routes": [{"conclusion": k, "inputs": v} for k, v in routes.items()],
        },
    )
    start = time.monotonic()
    mg = [sys.executable, "-I", "-m", "mathgraph_check.codex_hook"]
    state = control / "mathgraph-state"
    required(
        cli(
            mg
            + [
                "adopt",
                "--state",
                str(state),
                "--root",
                str(root),
                "--checker",
                str(wrapper),
                "--timeout",
                "70",
            ],
            root,
        )
    )
    setup_seconds["mathgraph_adoption_with_baseline"] = round(
        time.monotonic() - start, 4
    )
    start = time.monotonic()
    ap = root / ".apatch"
    (ap / "specs").mkdir(parents=True)
    specs = root / "docs/specs"
    specs.mkdir(parents=True)
    for k, identifier in IDS.items():
        script = ap / (k + ".py")
        script.write_text(
            "import os\nos.execv("
            + repr(str(wrapper))
            + ",["
            + repr(str(wrapper))
            + ","
            + repr(k)
            + "])\n"
        )
        spec = specs / (identifier + ".md")
        spec.write_text(
            f"# {identifier}\n\n## R1 Preserve {k}\nverify: python3 .apatch/{k}.py\n"
        )
        save(
            ap / "specs" / (identifier + ".json"),
            {"id": identifier, "source_path": rel(spec)},
        )
    save(
        ap / "conformance.json",
        {
            "enabled": True,
            "mode": "blocking",
            "live_verify": True,
            "contract": {"specs": list(IDS.values())},
            "block_on": ["drifted", "broken"],
        },
    )
    setup_seconds["apatch_configuration_only"] = round(time.monotonic() - start, 4)
    save(
        control / "setup.json",
        {
            "seconds": setup_seconds,
            "declared_paths": {k: len(v) for k, v in routes.items()},
            "apatch": required(cli([str(args.apatch), "--version"], root)).strip(),
            "lab": LAB_PIN,
            "core": CORE_PIN,
            "automated_setups": 1,
            "human_minutes": None,
        },
    )
    fresh_env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(
            str(root / "python" / n) for n in ["mcap", "mcap-ros2-support"]
        ),
    }
    oracle = json.loads((kit / "oracle.json").read_text())
    cases = json.loads((kit / "casebook.json").read_text())["claims"][SUPPLIER]

    def adjudicate():
        result = subprocess.run(
            [sys.executable, private / "witness.py", SUPPLIER, "--observe-cases"],
            cwd=root,
            env=fresh_env,
            input=json.dumps({"inputs": {k: v["input"] for k, v in cases.items()}}),
            text=True,
            capture_output=True,
            timeout=45,
            check=True,
        )
        supply = json.loads(result.stdout)["observed"]
        scores = {k: (supply[k] == v["expected"]) for k, v in cases.items()}
        actual = json.loads(
            required(
                cli(
                    [
                        sys.executable,
                        private / "downstream_check.py",
                        root / "lab",
                        root / "core",
                    ],
                    root,
                    fresh_env,
                )
            )
        )
        children = {}
        for mode in ["reuse_after_reset", "fresh_context"]:
            assert [len(x) for x in actual[mode]] == [len(f) for f in oracle]
            children[mode] = [
                [a == b for a, b in zip(afile, bfile, strict=True)]
                for afile, bfile in zip(oracle, actual[mode], strict=True)
            ]
        return {
            "supplier_case_passes": scores,
            "downstream_message_passes": children,
            "downstream_values": actual,
        }

    def gate(arm, env):
        if arm == "ordinary":
            rows = {k: cli([str(wrapper), k], root, env) for k in IDS}
            return {k: STATUSES[v.returncode] for k, v in rows.items()}, {
                "exit_by_claim": {k: v.returncode for k, v in rows.items()}
            }
        if arm == "mathgraph":
            proc = cli(
                mg + ["gate", "--state", str(state), "--session", "field"], root, env
            )
            result = json.loads(proc.stdout)
            return {k: result["results"][k]["status"] for k in IDS}, {
                "exit": proc.returncode,
                "snapshot": result["snapshot"],
            }
        proc = cli(
            [
                str(args.apatch),
                "conformance",
                "gate",
                "--live",
                "--blocking",
                "--exhaustive",
                "--jobs",
                "1",
                "--json",
                "--target-dir",
                str(root),
            ],
            root,
            env,
        )
        result = json.loads(proc.stdout)
        assert result["verified_live"] == result["gated"] == 2, result
        return {
            k: (
                "FAIL"
                if s in result["drifted"]
                else "UNKNOWN"
                if s in result["broken"]
                else "PASS"
            )
            for k, s in IDS.items()
        }, {"exit": proc.returncode, "buckets": result["buckets"]}

    report = []
    for i, (label, supplier, consumer) in enumerate(EVENTS):
        if label in ("unrelated", "unchanged-failure"):
            (root / "notes.txt").write_text(label)
        elif label == "released-dependency":
            decoder.write_bytes(faulty)
        elif label == "restore-dependency":
            decoder.write_bytes(repaired)
        elif label == "consumer-axis-swap":
            reader.write_text(swapped)
        elif label == "restore-consumer":
            reader.write_text(original)
        elif label.endswith("-witness"):
            filename = "downstream_check.py" if "consumer" in label else "witness.py"
            if label.startswith("withdraw"):
                (kit / filename).unlink()
            else:
                shutil.copyfile(private / filename, kit / filename)
        truth = adjudicate()
        expected = dict(zip(IDS, (supplier, consumer), strict=True))
        for k, v in [
            (SUPPLIER, all(truth["supplier_case_passes"].values())),
            (
                CONSUMER,
                all(
                    all(all(f) for f in modes)
                    for modes in truth["downstream_message_passes"].values()
                ),
            ),
        ]:
            if expected[k] != "UNKNOWN":
                assert (expected[k] == "PASS") == v, (label, k)
        row = {"phase": label, "expected": expected, "oracle": truth, "gates": []}
        for j, policy in enumerate(("fresh", "cached")):
            for arm in ARMS[(i + j) % 3 :] + ARMS[: (i + j) % 3]:
                env = {
                    **os.environ,
                    "FIELD_ARM": arm,
                    "FIELD_POLICY": policy,
                    "FIELD_PHASE": label,
                }
                start = time.monotonic()
                outcomes, meta = gate(arm, env)
                seconds = round(time.monotonic() - start, 4)
                row["gates"].append(
                    dict(
                        arm=arm,
                        policy=policy,
                        verdicts=outcomes,
                        seconds=seconds,
                        **meta,
                    )
                )
        report.append(row)
        save(control / "events.json", report)
        print(label, expected, flush=True)
    lines = [
        json.loads(line) for line in (control / "calls.jsonl").read_text().splitlines()
    ]
    stats = {}
    for arm in ARMS:
        stats[arm] = {}
        for policy in ("fresh", "cached"):
            obs = [c for c in lines if c["arm"] == arm and c["policy"] == policy]
            assert len(obs) == 2 * len(EVENTS), (arm, policy, len(obs))
            gates = [
                (r, g)
                for r in report
                for g in r["gates"]
                if g["arm"] == arm and g["policy"] == policy
            ]
            wrong = [
                (r["phase"], k, w, g["verdicts"][k])
                for r, g in gates
                for k, w in r["expected"].items()
                if g["verdicts"][k] != w
            ]
            wrong_pass = sum(actual == "PASS" for _, _, _, actual in wrong)
            wrong_exit = [
                r["phase"]
                for r, g in gates
                if "exit" in g
                and (g["exit"] == 0) != all(v == "PASS" for v in r["expected"].values())
            ]
            stats[arm][policy] = {
                "claim_verdicts": len(obs),
                "misses": wrong,
                "wrong_pass": wrong_pass,
                "gate_exit_disagreements": wrong_exit,
                "expensive_checks": sum(not c["hit"] for c in obs),
                "cache_hits": sum(c["hit"] for c in obs),
                "total_gate_seconds": round(sum(g["seconds"] for _, g in gates), 4),
            }
    save(control / "summary.json", stats)
    print("FIELD_SUMMARY=" + json.dumps(stats, sort_keys=True), flush=True)
    assert all(
        not actual["misses"] and not actual["gate_exit_disagreements"]
        for policies in stats.values()
        for actual in policies.values()
    ), stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for option in ("lab", "core", "wheels", "apatch", "work", "out", "bags"):
        parser.add_argument("--" + option, type=Path, required=option != "bags")
    run(parser.parse_args())
