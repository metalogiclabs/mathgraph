"""Fixed-rule native replay of the direct-decoder coverage receipt.
No network telemetry, control or account access. The only claim is about recorded eligible estimates.
"""
import json, math, tempfile
from pathlib import Path
from qualify import acquire, SOURCES
from pymavlink import mavutil
from pyulog import ULog

ROOT = Path(__file__).resolve().parent
OUT = Path("flight-coverage-results")
OUT.mkdir(exist_ok=True)
receipt = json.loads((ROOT/"coverage-receipt.json").read_text())

def ardu(path):
    log=mavutil.mavlink_connection(str(path))
    rows=[]
    while True:
        msg=log.recv_match(type="EKF1")
        if msg is None:
            break
        d=msg.to_dict()
        rows.append((int(d["TimeMS"])*1000,float(d["VN"]),float(d["VE"]),True))
    return rows

def px(path):
    d=ULog(str(path)).get_dataset("vehicle_local_position",0).data
    assert "v_xy_valid" in d
    return [(int(t),float(n),float(e),bool(v)) for t,n,e,v in zip(d["timestamp"],d["vx"],d["vy"],d["v_xy_valid"],strict=True)]

def evaluate(raw):
    rows=[(t,math.hypot(n,e)) for t,n,e,valid in raw if valid and all(map(math.isfinite,(n,e)))]
    assert rows and all(t0<=t1 for (t0,_),(t1,_) in zip(rows,rows[1:]))
    n=len(rows); k=min(100,n)
    keep={0} if k==1 else {i*(n-1)//(k-1) for i in range(k)}
    subset=[x for i,x in enumerate(rows) if i in keep]
    start,end=rows[0][0],rows[-1][0]
    def bucket(t): return min(9,(t-start)*10//(end-start)) if end>start else 0
    peak=max(rows,key=lambda x:x[1]); rp=max(subset,key=lambda x:x[1])
    windows=[]
    sharp={"refuted":0,"supported":0,"uncertain":0,"wrong":0}
    for j in range(10):
        full=[x for x in rows if bucket(x[0])==j]
        retained=[x for x in subset if bucket(x[0])==j]
        assert full and retained
        f=max(full,key=lambda x:x[1]); p=max(retained,key=lambda x:x[1])
        aug=max([*retained,peak],key=lambda x:x[1]) if bucket(peak[0])==j else p
        values=sorted({x[1] for x in full})
        ts={0.,*values,*((a+b)/2 for a,b in zip(values,values[1:]))}
        false=afalse=unknown=refuted=supported=wrong=0
        for T in ts:
            actual=not any(v>T for _,v in full)
            naive=not any(v>T for _,v in retained)
            if actual!=(f[1]<=T): wrong+=1
            false+=int(naive and not actual)
            afalse+=int(aug[1]<=T and not actual)
            if not naive:
                refuted+=1
                wrong+=int(actual)
            elif len(retained)==len(full) or peak[1]<=T:
                supported+=1
                wrong+=int(not actual)
            else:
                unknown+=1
            # Also consume the available exact global peak as a positive witness
            # within its own window. The original frozen rule stays unchanged.
            if aug[1]>T:
                sharp["refuted"]+=1
                sharp["wrong"]+=int(actual)
            elif len(retained)==len(full) or peak[1]<=T:
                sharp["supported"]+=1
                sharp["wrong"]+=int(not actual)
            else:
                sharp["uncertain"]+=1
        assert wrong==0 and sharp["wrong"]==0
        windows.append(dict(j=j,n=len(full),k=len(retained),sourceMax=f[1],sourceMaxTimeUs=f[0]-start,trackMax=p[1],trackMaxTimeUs=p[0]-start,augmentedMax=aug[1],blindWidth=f[1]-p[1],remainingBlindWidth=f[1]-aug[1],thresholds=len(ts),falseSupport=false,augmentedFalse=afalse,uncertain=unknown,refuted=refuted,supported=supported,wrong=wrong,firstTimeUs=full[0][0]-start,lastTimeUs=full[-1][0]-start))
    return dict(rawRows=len(raw),n=n,k=k,excluded=len(raw)-n,durationUs=end-start,globalMax=peak[1],globalMaxTimeUs=peak[0]-start,projectionMax=rp[1],globalWindow=bucket(peak[0]),windows=windows,sharp=sharp)

def close(a,b,key):
    if isinstance(a,float) or isinstance(b,float):
        assert math.isclose(a,b,abs_tol=1e-10,rel_tol=1e-10),(key,a,b)
    else:
        assert a==b,(key,a,b)

with tempfile.TemporaryDirectory() as d:
    a,b=[acquire(d,s) for s in SOURCES]
    results=[]
    for expected,raw in zip(receipt["results"],(ardu(a),px(b)),strict=True):
        r=evaluate(raw)
        for key,val in r.items():
            if key not in ("windows","sharp"):
                close(val,expected[key],key)
        for w,e in zip(r["windows"],expected["windows"],strict=True):
            for key,val in w.items():
                close(val,e[key],(expected["stack"],w["j"],key))
        r.update(stack=expected["stack"],sha=expected["sha"],schema=expected["schema"])
        results.append(r)
    windows=[w for r in results for w in r["windows"]]
    totals={key:sum(w[key] for w in windows) for key in ("thresholds","falseSupport","augmentedFalse","uncertain","refuted","supported","wrong")}
    totals.update(validRows=sum(r["n"] for r in results),totalWindows=len(windows),hidden=sum(w["blindWidth"]>0 for w in windows),hiddenWithGlobalMax=sum(w["remainingBlindWidth"]>0 for w in windows))
    assert totals["validRows"]==3993 and totals["hidden"]==17 and totals["hiddenWithGlobalMax"]==15
    assert totals["thresholds"]==7939 and totals["falseSupport"]==320 and totals["augmentedFalse"]==278 and totals["wrong"]==0
    sharp={k:sum(r["sharp"][k] for r in results) for k in ("refuted","supported","uncertain","wrong")}
    # These totals are independently determined from the frozen direct receipt:
    # the augmented exact maximum refutes the 42 extra cases in its own window.
    assert sharp=={"refuted":7641,"supported":2,"uncertain":296,"wrong":0},sharp
    totals["augmentedGuard"]=sharp
    print("COVERAGE_AUGMENTED_GUARD",json.dumps(sharp),flush=True)
    output={"freeze":receipt["freeze"],"nativeResults":results,"totals":totals,"directReceiptMatched":True}
    (OUT/"native-coverage.json").write_text(json.dumps(output,indent=2))
    print("COVERAGE_NATIVE",json.dumps(totals),flush=True)
