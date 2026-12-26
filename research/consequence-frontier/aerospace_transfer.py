"""Read-only retrospective transfer to source-pinned public aerospace evidence.

No subject code or artifact executable is run. Exact numerical checks are
recomputed from native receipts. The Nyx test verdicts are classified again
from raw Cargo receipts. Statistical independence and owner-approved loss are
NOT claimed; costs are benchmark credits only.
"""
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import re
import sys
import zipfile

PINS = {
    "anise": ("436f150f99692a65bee8ea76054ad6cd8d04569aacf4182604a86d6d0828c7d7", 47767849556),
    "nyx": ("4d7bdfebd37e6979dd4a6d1e372fed07a7eda9db4050153519fe6707e013c1f7", 47766297354),
    "eclipse": ("992650608c147fa73c2ccf1f72a2d2cbee480c03b01a9182ff18c1200555d896", 51969787958),
}

def archive(name, folder):
    path = folder / (name + ".zip")
    data = path.read_bytes()
    digest = sha256(data).hexdigest()
    assert digest == PINS[name][0], (name, digest)
    with zipfile.ZipFile(path) as z:
        # Read JSON only, never extract paths or execute artifact contents.
        return {p: json.loads(z.read(p)) for p in z.namelist() if p.endswith(".json")}

def one(data, suffix):
    hits = [v for k, v in data.items() if k == suffix or k.endswith("/" + suffix)]
    assert len(hits) == 1, (suffix, len(hits))
    return hits[0]

def dot(a, b):
    return sum(x*y for x,y in zip(a,b))

def gram_and_det(m):
    a,b,c = [[F(x) for x in row] for row in m]
    cols = list(zip(a,b,c))
    error = max(abs(dot(x,y)-int(i==j)) for i,x in enumerate(cols) for j,y in enumerate(cols))
    det = a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
    return error, det

def anise(folder):
    data = archive("anise", folder)
    q = one(data, "qualification.json")
    assert q["external_revisions"] == {
        "base":"d677715f3827dddf07f6bf7c64a6c49b6c998621",
        "head":"d9c5b467ffa4f4bd25b173df38227479ae4c72f6"}
    assert q["contract_sha256"] == "53a2507734243527e519c77d0588acd93e5645592eed4bda3dc130a962362e1a"
    logs = [v for k,v in data.items() if "native-logs/" in k]
    assert len(logs)==q["native_executions"]==18
    rows=[]
    for stage,commit in q["consumer_revisions"].items():
        for variant in ("XY","XZ","YZ"):
            selected=[r for r in logs if r["source_commit"]==commit and r["variant"]==variant]
            assert selected and all(r["returncode"]==0 and r["inputs_sha256"][".mathgraph/contract.json"]==q["contract_sha256"] for r in selected)
            raw=[json.loads(r["stdout"]) for r in selected]
            assert all(x==raw[0] for x in raw), (stage,variant)
            matrices=raw[0]["matrices"]
            assert raw[0]["variant"]==variant and len(matrices)==28
            assert len({r["id"] for r in matrices})==28
            for r in matrices:
                assert len(r["matrix"])==3 and all(len(x)==3 for x in r["matrix"])
                error,det=gram_and_det(r["matrix"])
                weak=error<=F(1,10**10)
                orientation=abs(det-1)<=F(1,10**10)
                rows.append(dict(id=f'{stage}/{variant}/{r["id"]}',stage=stage,
                    weak=weak, strong=orientation, truth=weak and orientation))
    assert len(rows)==168
    return rows, dict(native_receipts=len(logs),source=q["external_revisions"],
                      extra_observations="determinant predicate over same native matrix",
                      benchmark_unit="one native matrix")

def cargo_status(r):
    name=re.escape(r["test"])
    selected=re.findall(r"^test "+name+r" \.\.\. (ok|FAILED)$",r["stdout"],re.M)
    if selected==["ok"] and r["returncode"]==0 and re.search(r"^test result: ok\. 1 passed; 0 failed;",r["stdout"],re.M):
        return "PASS"
    if selected==["FAILED"] and r["returncode"]==101 and re.search(r"^test result: FAILED\. 0 passed; 1 failed;",r["stdout"],re.M):
        return "FAIL"
    return "UNKNOWN"

def nyx(folder):
    data=archive("nyx",folder)
    q=one(data,"qualification.json")
    assert q["upstream"]["repaired_revision"]=="7d3253506471a7b9ff58e87fbee50e4a025e0b3f"
    assert q["upstream"]["historical_exporter_revision"]=="09ab47dd4233ad3b80efc64479bf5339739b5570"
    logs=[v for k,v in data.items() if "native-logs/" in k]
    assert len(logs)==q["native_executions"]==24
    rows=[]
    for stage in ("Repaired upstream baseline","Historical exporter regression","Upstream repair restored"):
        milestone=q["milestones"][stage]
        verdict={}
        for claim in ("homogeneous","mixed","filtered"):
            selected=[r for r in logs if r["source_commit"]==milestone["commit"] and r["claim"]==claim]
            assert selected and all(r["inputs_sha256"]["Cargo.lock"]==q["cargo_lock_sha256"] for r in selected)
            statuses={cargo_status(r) for r in selected}
            assert statuses=={milestone["claims"][claim]} and "UNKNOWN" not in statuses
            verdict[claim]=statuses=={"PASS"}
        weak=verdict["homogeneous"]
        strong=verdict["mixed"] and verdict["filtered"]
        rows.append(dict(id=stage,stage="historical" if stage=="Historical exporter regression" else "repaired",
                         weak=weak,strong=strong,truth=weak and strong,checks=verdict))
    return rows,dict(native_receipts=len(logs),source=q["upstream"],
                     benchmark_unit="one instrumented exporter state",
                     extra_observations="two upstream native sample assertions; their conjunction is one bit, NOT one check")

def visibility(r):
    scale=5*2**60
    def vector(name):
        v=[F(x)*scale for x in r[name]]
        assert all(x.denominator==1 for x in v)
        return [int(x) for x in v]
    sc=vector("sc")
    s=[a-b for a,b in zip(vector("sun"),sc)]
    p=[a-b for a,b in zip(vector("earth"),sc)]
    rs,rp=695000000*scale,31890683*(scale//5)
    ss,pp,sp=dot(s,s),dot(p,p),dot(s,p)
    lhs=sp-rs*rp;rhs=(ss-rs**2)*(pp-rp**2)
    assert ss>rs**2 and pp>rp**2 and rp**2*ss>rs**2*pp and lhs>0
    assert lhs==r["lhs"] and rhs==r["rhs"]
    result=lhs**2<rhs
    assert result==(r["oracle"]>0)
    return result

def eclipse(folder):
    data=archive("eclipse",folder)
    rows0=one(data,"tested.json")
    original=one(data,"records.json")
    assert len(rows0)==len(original)==180
    for a,b in zip(rows0,original):
        assert all(a[k]==v for k,v in b.items())
    byhost=defaultdict(list)
    for r in rows0:
        byhost[r["host"]].append(r)
    assert set(byhost)=={"ubuntu-24.04","ubuntu-24.04-arm"}
    x,y=byhost["ubuntu-24.04"],byhost["ubuntu-24.04-arm"]
    assert len(x)==len(y)==90
    rows=[]
    for i,(a,b) in enumerate(zip(x,y)):
        assert a["offset"]==b["offset"]
        refs=[visibility(r) for r in (a,b)]
        for r,ref in zip((a,b),refs):
            assert all((r[k]>0)==ref for k in ("x86fixed","armfixed","rvfixed"))
        stock=[r["light"]>0 for r in (a,b)]
        weak=stock[0]==stock[1]
        truth=all(v==t for v,t in zip(stock,refs))
        # Distinct physical messages on the two hosts: assess BOTH individually.
        rows.append(dict(id=f"{i}/{a['offset']}",stage="25 coarse" if i<25 else "65 adjacent",
                         weak=weak,strong=truth,truth=truth,stock=stock,reference=refs))
    return rows,dict(native_rows=180,paired_rows=90,source="Basilisk 2.13.0 scenario; instrumented fork candidate, not merged PR",
                     benchmark_unit="one paired host observation",
                     extra_observations="exact independent geometry classification for each host; NOT two additional replicas",
                     fixed_classification_checks=180*3)

ACTIONS=("REJECT","AUTHORIZE","DEFER")
def loss(truth,action,false_authorize=100,defer=5):
    if action=="DEFER": return defer
    if action=="AUTHORIZE" and not truth: return false_authorize
    if action=="REJECT" and truth: return 1
    return 0

def summarize(rows,decisions,price=100,defer=5):
    assert len(rows)==len(decisions)
    cost=[loss(r["truth"],a,price,defer) for r,a in zip(rows,decisions)]
    return dict(n=len(rows),false_authorize=sum(a=="AUTHORIZE" and not r["truth"] for r,a in zip(rows,decisions)),
        false_reject=sum(a=="REJECT" and r["truth"] for r,a in zip(rows,decisions)),
        defer=decisions.count("DEFER"),worst=max(cost),total=sum(cost))

def fibers(rows,fields):
    out=defaultdict(list)
    for r in rows: out[tuple(r[f] for f in fields)].append(r)
    return out

def optimum(rows,fields,price=100,defer=5):
    groups=fibers(rows,fields)
    p={k:min(ACTIONS,key=lambda a:(max(loss(r["truth"],a,price,defer) for r in v),
                                 sum(loss(r["truth"],a,price,defer) for r in v),a))
       for k,v in groups.items()}
    outcome=summarize(rows,[p[tuple(r[f] for f in fields)] for r in rows],price,defer)
    # Separate complete optimizer, not using the fitted decoder.
    best=min(max(loss(r["truth"],a,price,defer) for v,a in zip(groups.values(),choices) for r in v)
             for choices in itertools.product(ACTIONS,repeat=len(groups)))
    assert best==outcome["worst"]
    return outcome

def assess(rows):
    weak=[("AUTHORIZE" if r["weak"] else "REJECT") for r in rows]
    # Generic sound finite admission: certify with an independently justified
    # observation. The reference predicate is ALSO visible to the full CI comparator.
    full=[("AUTHORIZE" if r["weak"] and r["strong"] else "REJECT") for r in rows]
    # Eclipse agreement is insufficient even when disagreement happens to be harmless.
    # Do not reject a verified correct world merely because a weak proxy disagreed.
    # A physically correct pair necessarily agrees in this recorded model; assert rather
    # than generalize the condition to arbitrary worlds.
    assert all((r["weak"] and r["strong"])==r["truth"] for r in rows)
    weakfib=fibers(rows,("weak",))
    mixed=[v for v in weakfib.values() if len({r["truth"] for r in v})>1]
    witness=[dict(id=r["id"],weak=r["weak"],truth=r["truth"]) for v in mixed
             for r in [next(r for r in v if r["truth"]),next(r for r in v if not r["truth"])]]
    missing=["DEFER" if r["weak"] else "REJECT" for r in rows]
    # Model expansion / held-back native failures: fit on reference-passing rows only.
    # This is a retrospective counterfactual, not blinded transfer.
    clean=[r for r in rows if r["truth"]]
    bad=[r for r in rows if not r["truth"]]
    clean_keys={r["weak"] for r in clean}
    expansion=summarize(bad,["AUTHORIZE" if r["weak"] in clean_keys else "DEFER" for r in bad]) if bad else None
    return dict(proxy=summarize(rows,weak),full_ci_equal_evidence=summarize(rows,full),
        strong_frontier=summarize(rows,full),missing_witness=summarize(rows,missing),
        minimum_extra_binary_observation_on_recorded_fibers=int(bool(mixed)),
        mixed_fibers=len(mixed),collision_witness=witness,model_expansion=expansion,
        sensitivity=[dict(false_authorize_price=p,proxy=optimum(rows,("weak",),p),
                          with_witness=optimum(rows,("weak","strong"),p))
                     for p in (1,5,10,100,1000)])

def main():
    folder=Path(sys.argv[1])
    report={}
    for name,loader in (("anise",anise),("nyx",nyx),("eclipse",eclipse)):
        try:
            rows,provenance=loader(folder)
            report[name]=dict(status="REPLAYED_BOUNDED",provenance=provenance,
                              pinned_artifact_sha256=PINS[name][0],
                              result=assess(rows),rows=rows)
        except (FileNotFoundError, OSError, ValueError, AssertionError, KeyError) as e:
            report[name]=dict(status="UNKNOWN",error=repr(e))
    Path("transfer-result.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:{x:y for x,y in v.items() if x!="rows"} for k,v in report.items()},indent=2,sort_keys=True))
    assert all(v["status"]=="REPLAYED_BOUNDED" for v in report.values()), "one or more sources unqualified"

if __name__=="__main__":
    main()
