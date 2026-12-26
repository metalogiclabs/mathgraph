"""Fresh runner-seeded native holdout for the frozen ANISE #933 contract.

No PR diff or expected output is used by this harness; the historical defect is
already known to the researchers. This is input holdout, not PR-level blinding.
"""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess

from aerospace_transfer import gram_and_det, assess

BASE="d677715f3827dddf07f6bf7c64a6c49b6c998621"
HEAD="d9c5b467ffa4f4bd25b173df38227479ae4c72f6"
HARNESS="b9472ffdbe4d29a1777294c9373e37601e83ebc0"

def command(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True)

def generate(seed):
    rng=random.Random(seed)
    cases=[]
    while len(cases)<96:
        a=[rng.randint(-2048,2048) for _ in range(3)]
        v=[rng.randint(-2048,2048) for _ in range(3)]
        b=[a[1]*v[2]-a[2]*v[1],a[2]*v[0]-a[0]*v[2],a[0]*v[1]-a[1]*v[0]]
        if not any(a) or not any(b): continue
        # Uniform scales per vector preserve exact perpendicularity.
        sa,sb=2.0**rng.randint(-10,10),2.0**rng.randint(-10,10)
        a,b=[x*sa for x in a],[x*sb for x in b]
        assert sum(Fraction(x)*Fraction(y) for x,y in zip(a,b))==0
        cases.append(dict(id=f"holdout-{len(cases):03}",primary=a,secondary=b))
    return cases

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--probe",type=Path,required=True)
    p.add_argument("--lock",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,required=True)
    args=p.parse_args()
    root=args.source.resolve(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=False)
    fixtures=generate(args.seed)
    contract=out/"fixtures.json"
    contract.write_text(json.dumps(dict(fixtures=fixtures),sort_keys=True)+"\n")
    native=root/".mathgraph/native"
    rows=[]
    for stage,revision in (("base",BASE),("head",HEAD)):
        command("git","checkout","--detach",revision,cwd=root)
        assert command("git","rev-parse","HEAD",cwd=root).strip()==revision
        assert not command("git","diff","--name-only",cwd=root).strip()
        native.mkdir(parents=True,exist_ok=True)
        (native/"main.rs").write_bytes(args.probe.read_bytes())
        (native/"Cargo.lock").write_bytes(args.lock.read_bytes())
        (native/"Cargo.toml").write_text("""[package]
name = "mathgraph-anise-probe"
version = "0.1.0"
edition = "2024"
license = "MPL-2.0"
[workspace]
[dependencies]
anise = { path = "../../anise", features = ["analysis"] }
hifitime = "4.3.1"
serde_json = "1"
[[bin]]
name = "mathgraph-anise-probe"
path = "main.rs"
[profile.dev]
debug = 0
incremental = false
""")
        build=subprocess.run(["cargo","build","--locked","-j","2","--manifest-path",str(native/"Cargo.toml")],
                            capture_output=True,text=True)
        (out/(stage+"-build.log")).write_text(build.stdout+build.stderr)
        assert build.returncode==0,(stage,"build UNKNOWN")
        executable=Path(os.environ["CARGO_TARGET_DIR"])/"debug/mathgraph-anise-probe"
        binary_sha=sha256(executable.read_bytes()).hexdigest()
        for variant in ("XY","XZ","YZ"):
            raw=command(str(executable),str(contract),variant)
            (out/(stage+"-"+variant+".json")).write_text(raw)
            doc=json.loads(raw)
            assert doc["variant"]==variant
            assert [r["id"] for r in doc["matrices"]]==[r["id"] for r in fixtures]
            for r in doc["matrices"]:
                error,det=gram_and_det(r["matrix"])
                weak=error<=Fraction(1,10**10)
                hand=abs(det-1)<=Fraction(1,10**10)
                rows.append(dict(id=stage+"/"+variant+"/"+r["id"],stage=stage,
                    weak=weak,strong=hand,truth=weak and hand,
                    binary_sha256=binary_sha))
    assert len(rows)==576
    summary=dict(seed=args.seed,fixture_sha256=sha256(contract.read_bytes()).hexdigest(),
        input_count=len(fixtures),source=dict(base=BASE,head=HEAD,harness=HARNESS),
        probe_sha256=sha256(args.probe.read_bytes()).hexdigest(),
        lock_sha256=sha256(args.lock.read_bytes()).hexdigest(),
        by_stage={s:assess([r for r in rows if r["stage"]==s]) for s in ("base","head")},
        all=assess(rows),boundary="Known PR family, fresh runner-seeded inputs only; no owner-approved losses")
    (out/"summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True))
    print(json.dumps(summary,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
