"""Independent read-only audit of fresh native ANISE holdout artifact."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import sys
import zipfile

data=Path(sys.argv[1]).read_bytes()
assert sha256(data).hexdigest()=="25e6677805f47ae7164800f39c9f5a2f18c193b21bfa3a138409a7bbb2eaa98d"
with zipfile.ZipFile(sys.argv[1]) as z:
    files={Path(p).name:z.read(p) for p in z.namelist() if p.endswith(".json")}
fixtures=json.loads(files["fixtures.json"])["fixtures"]
summary=json.loads(files["summary.json"])
assert summary["seed"]==51972962425
assert sha256(files["fixtures.json"]).hexdigest()==summary["fixture_sha256"]=="f5bcdcb2b36d305a7440e393297a228bcc350316adaff20710d43c224f0c8694"
assert len(fixtures)==96 and len({r["id"] for r in fixtures})==96
for r in fixtures:
    a,b=r["primary"],r["secondary"]
    assert any(a) and any(b) and sum(F(x)*F(y) for x,y in zip(a,b))==0
rows=[]
for stage in ("base","head"):
    for variant in ("XY","XZ","YZ"):
        doc=json.loads(files[stage+"-"+variant+".json"])
        assert doc["variant"]==variant
        assert [r["id"] for r in doc["matrices"]]==[r["id"] for r in fixtures]
        for r in doc["matrices"]:
            m=[[F(x) for x in row] for row in r["matrix"]]
            # Independent Leibniz determinant formula, not the original cofactor helper.
            det=F(0)
            for p in permutations(range(3)):
                inversion=sum(p[i]>p[j] for i in range(3) for j in range(i+1,3))
                det+=(-1)**inversion*m[0][p[0]]*m[1][p[1]]*m[2][p[2]]
            gram=all(abs(sum(m[k][i]*m[k][j] for k in range(3))-int(i==j))<=F(1,10**10)
                     for i in range(3) for j in range(3))
            hand=abs(det-1)<=F(1,10**10)
            rows.append((stage,variant,gram,hand,gram and hand))
assert len(rows)==576
for stage in ("base","head"):
    group=[r for r in rows if r[0]==stage]
    wrong=sum(weak and not truth for _,_,weak,_,truth in group)
    assert wrong==summary["by_stage"][stage]["proxy"]["false_authorize"]
    assert len(group)==summary["by_stage"][stage]["proxy"]["n"]
counts={s:{v:sum(weak and not truth for ss,vv,weak,_,truth in rows if ss==s and vv==v) for v in ("XY","XZ","YZ")} for s in ("base","head")}
report=dict(counts=counts,n=len(rows),full_witness_errors=sum((weak and hand)!=truth for _,_,weak,hand,truth in rows),
            matrix_checks=len(rows),fixture_checks=len(fixtures),artifact_sha256=sha256(data).hexdigest())
print(json.dumps(report,indent=2))
Path("fresh-audit.json").write_text(json.dumps(report,indent=2)+"\n")
table=",\n  ".join("⟨"+", ".join(str(x).lower() for x in r[2:])+"⟩" for r in rows)
lean="""import Std
set_option maxRecDepth 12000
set_option maxHeartbeats 20000000
structure Row where
  weak : Bool
  extra : Bool
  truth : Bool
  deriving DecidableEq
def rows : List Row := [
  TABLE
]
theorem roster : rows.length = 576 := by decide
theorem false_authorizations : (rows.filter (fun r => r.weak && !r.truth)).length = 96 := by decide
theorem full_correct : rows.all (fun r => (r.weak && r.extra) == r.truth) = true := by decide
theorem zero_bits_insufficient :
    ¬ ∃ f : Bool → Bool, ∀ r ∈ rows, f r.weak = r.truth := by
  intro ⟨f,h⟩
  have a : (⟨true,true,true⟩ : Row) ∈ rows := by decide
  have b : (⟨true,false,false⟩ : Row) ∈ rows := by decide
  have x := h _ a
  have y := h _ b
  have z : true = false := x.symm.trans y
  cases z
#print axioms roster
#print axioms false_authorizations
#print axioms full_correct
#print axioms zero_bits_insufficient
""".replace("TABLE",table)
Path("FreshCertificate.lean").write_text(lean)
