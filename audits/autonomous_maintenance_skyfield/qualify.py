"""Retrospective, bounded native source experiment; see frozen PROTOCOL.md."""
import hashlib, json, os, subprocess, sys
from pathlib import Path
from decimal import Decimal
from datetime import date, timedelta
from mathgraph_check.claim_discovery import discover
from mathgraph_check.claim_profile import profile
from mathgraph_check.claim_impact import compare

subject=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
pin="31a6ed7584cd09b6e48e07546a4b5921e1cd5bb4"
def git(*args):
    return subprocess.check_output(["git","-C",str(subject),*args],text=True).strip()
def dump(name, data):
    (out/name).write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
def sha(raw): return hashlib.sha256(raw).hexdigest()
assert git("rev-parse","HEAD")==pin and not git("status","--porcelain")
doc=(subject/"documentation/time.rst").read_bytes()
assert hashlib.sha1(b"blob "+str(len(doc)).encode()+b"\0"+doc).hexdigest()=="3009d357572f547310e08cbd45cfc539e46af665"
(out/"time.txt").write_bytes(doc)
discovery=discover(out,["time.txt"],repository="metalogiclabs/python-skyfield",revision=pin)
dump("discovery.json",discovery)
matching=[c for c in discovery["candidates"] if "00–60" in c["text"] and "00–59" in c["text"]]
assert len(matching)==1
contract={"boundary":"Selected documented UTC rounding and shape behavior; experimental interpretation, not owner ratification.","claims":{
    "civil-label":{"expectation":"UTC labels are valid and carry at midnight; ordinary last second 59, inserted last second 60."},
    "scalar-vector":{"expectation":"Scalar and array formatting of identical times agree."},
    "mission-accuracy":{"expectation":"Meets mission-approved timing budget; no such budget supplied."}}}
contract_raw=(json.dumps(contract,sort_keys=True)+"\n").encode()
(out/"contract.json").write_bytes(contract_raw)
cases=[]
for d,leap in [("1972-06-29",False),("2012-06-29",False),("2016-12-30",False),("1972-06-30",True),("2012-06-30",True),("2016-12-31",True)]:
    day=date.fromisoformat(d); tomorrow=day+timedelta(days=1)
    for method,p in [("iso",n) for n in range(6)]+[("jpl",4)]:
        last=60 if leap else 59
        half=Decimal(last)+1-Decimal(5)*Decimal(10)**(-p-1)
        def label(day, hr, minute, second, last_fraction):
            if method=="iso":
                prefix=f"{day.isoformat()}T{hr:02}:{minute:02}:{second:02}"
                return prefix+("."+(("9" if last_fraction else "0")*p) if p else "")+"Z"
            return f"A.D. {day:%Y-%b-%d} {hr:02}:{minute:02}:{second:02}."+("9999" if last_fraction else "0000")+" UTC"
        before=label(day,23,59,last,True); after=label(tomorrow,0,0,0,False)
        for role,delta in [("below",Decimal("-0.0000001")),("tie",Decimal(0)),("above",Decimal("0.0000001"))]:
            cases.append({"date":d,"leap":leap,"method":method,"places":p,"role":role,"second":str(half+delta),"allowed":[before] if role=="below" else [after] if role=="above" else [before,after]})
dump("cases.json",cases)
probe=r"""
import sys,json
from collections import defaultdict
from datetime import date
from skyfield.api import load
cases=json.load(open(sys.argv[1]))
ts=load.timescale(builtin=True)
groups=defaultdict(list)
for i,c in enumerate(cases): groups[c["date"],c["method"],c["places"]].append((i,c))
result=[None]*len(cases)
for (d,m,p),group in groups.items():
    day=date.fromisoformat(d)
    def fmt(t): return t.utc_iso(places=p) if m=="iso" else t.utc_jpl()
    vector=fmt(ts.utc(day.year,day.month,day.day,23,59,[float(c["second"]) for _,c in group]))
    for (i,c),v in zip(group,vector):
        s=fmt(ts.utc(day.year,day.month,day.day,23,59,float(c["second"])))
        result[i]={**c,"scalar":s,"vector":v,"civil_pass":s in c["allowed"] and v in c["allowed"],"shape_pass":s==v}
assert all(r is not None for r in result)
print(json.dumps(result))
"""
source=subject/"skyfield/timelib.py"
original=source.read_bytes()
assert hashlib.sha1(b"blob "+str(len(original)).encode()+b"\0"+original).hexdigest()=="5fb7616ea933a56a57c40d15bccb794479f74ef1"
git("config","user.email","experiment@example.invalid");git("config","user.name","MathGraph bounded experiment")
env={**os.environ,"PYTHONPATH":str(subject),"PYTHONDONTWRITEBYTECODE":"1"}
def arm(name):
    rev=git("rev-parse","HEAD")
    assert not git("status","--porcelain")
    rows=json.loads(subprocess.check_output([sys.executable,"-c",probe,str(out/"cases.json")],cwd=subject,env=env,text=True))
    counts={k:sum(r[k] for r in rows) for k in ("civil_pass","shape_pass")}
    obs={"revision":rev,"contract_sha256":sha(contract_raw),"claims":{
        c:{"status":"PASS" if counts[k]==len(rows) else "FAIL","method":"native execution with independent decimal/calendar reference","reference":name+".json","scope":"frozen finite inputs"}
        for c,k in [("civil-label","civil_pass"),("scalar-vector","shape_pass")]}}
    result={"revision":rev,"source_sha256":sha(source.read_bytes()),"cases":len(rows),"counts":counts,"rows":rows,"observation":obs,"profile":profile(contract_raw,obs,revision=rev)}
    dump(name+".json",result)
    print(name,rev,counts,"/",len(rows),flush=True)
    return result
baseline=arm("original")
old=b"        seconds = seconds + seconds2  # not +=, which would modify cached array\n        ts = self.ts\n"
new=b"        seconds = seconds + seconds2  # not +=, which would modify cached array\n        # Keep the civil calendar carry ahead of float rounding in _utc_tuple.\n        carry = (offset != 0.0) & (fr >= 1.0 - 8e-15)\n        seconds = seconds + carry\n        fr = where(carry, 0.0, fr)\n        ts = self.ts\n"
assert original.count(old)==1
candidate=original.replace(old,new)
source.write_bytes(candidate)
manifest=subject/".mathgraph/claim-dependencies.json"
manifest.parent.mkdir(exist_ok=True)
assert not manifest.exists()
manifest.write_text(json.dumps({"version":1,"claims":{"civil-label":"UTC civil labels","scalar-vector":"UTC scalar/array agreement","documentation":"Published UTC rules","mission-accuracy":"Owner-approved mission timing accuracy"},"routes":[{"conclusion":"civil-label","inputs":["skyfield/timelib.py","documentation/time.rst"]},{"conclusion":"scalar-vector","inputs":["skyfield/timelib.py"]},{"conclusion":"documentation","inputs":["documentation/time.rst"]}]},indent=2)+"\n")
git("add","skyfield/timelib.py",".mathgraph/claim-dependencies.json")
git("commit","-m","experiment: bounded rounding candidate and proposed dependency routes")
repaired=arm("repair")
(out/"candidate.patch").write_text(git("diff",pin,repaired["revision"],"--","skyfield/timelib.py")+"\n")
source.write_bytes(original);git("add","skyfield/timelib.py");git("commit","-m","experiment: withdraw repair")
withdrawn=arm("withdrawal")
os.chdir(subject)
impact=compare(repaired["revision"],withdrawn["revision"])
dump("withdrawal-impact.json",impact)
stale=profile(contract_raw,repaired["observation"],revision=withdrawn["revision"])
dump("stale-profile.json",stale)
source.write_bytes(candidate)
git("add","skyfield/timelib.py");git("commit","-m","experiment: restore candidate")
restored=arm("restored")
assert candidate.count(b"offset = 0.5 / power_of_ten")==1
source.write_bytes(candidate.replace(b"offset = 0.5 / power_of_ten",b"offset = 0.4 / power_of_ten"))
git("add","skyfield/timelib.py");git("commit","-m","experiment: separate changed rounding mutation")
mutation=arm("mutation")
dump("mutation-impact.json",compare(restored["revision"],mutation["revision"]))
git("checkout","--detach",restored["revision"])
(subject/"mathgraph-unrelated-control.txt").write_text("Unrelated control.\n")
git("add","mathgraph-unrelated-control.txt");git("commit","-m","experiment: unrelated file control")
unrelated=compare(restored["revision"],git("rev-parse","HEAD"))
dump("unrelated-impact.json",unrelated)
def status(report): return {r["id"]:r["status"] for r in report["claims"]}
expected={"civil-label":"Recheck","scalar-vector":"Recheck","documentation":"No declared impact","mission-accuracy":"Unknown"}
controls={"original_counterexample":baseline["counts"]["civil_pass"]<len(cases),"repair_all":all(n==len(cases) for n in repaired["counts"].values()),"withdrawal_same":baseline["rows"]==withdrawn["rows"],"restored_same":repaired["rows"]==restored["rows"],"mutation_fails":mutation["counts"]["civil_pass"]<len(cases),"withdrawal_impact":status(impact)==expected,"stale_all_unknown":stale["proposed_inventory"]["unknown"]==3,"unrelated_intact":status(unrelated)=={"civil-label":"No declared impact","scalar-vector":"No declared impact","documentation":"No declared impact","mission-accuracy":"Unknown"},"mission_unknown":repaired["profile"]["claims"]["mission-accuracy"]["status"]=="UNKNOWN"}
dump("summary.json",{"controls":controls,"source_pin":pin,"discovery_candidates":discovery["counts"],"requirement_candidate":matching[0]["id"],"arms":{k:{a:v[a] for a in ["revision","source_sha256","counts","cases"]} for k,v in [("original",baseline),("repair",repaired),("withdrawal",withdrawn),("restored",restored),("mutation",mutation)]},"boundary":"retrospective; no independent owner ratification, no live App or autonomous semantic discovery, finite corpus; existing MathGraph discovery/profile/impact reused; no auto merge"})
print(json.dumps(controls,sort_keys=True),flush=True)
assert all(controls.values()),controls
