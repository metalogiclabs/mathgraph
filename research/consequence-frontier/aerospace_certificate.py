"""Generate a Lean certificate for the exact archived Boolean tables.

Trust boundary: Python extraction and artifact identities are checked separately;
Lean verifies only the emitted finite decisions and the generic collision law.
"""
import json
from pathlib import Path

data=json.loads(Path("transfer-result.json").read_text())
assert set(data)=={"anise","nyx","eclipse"}
header="""import Std
set_option maxRecDepth 10000
set_option maxHeartbeats 10000000

structure Row where
  weak : Bool
  witness : Bool
  truth : Bool
  deriving DecidableEq

def consistent (r : Row) : Bool := (r.weak && r.witness) == r.truth

theorem collision {rows : List Row} (a b : Row)
    (ha : a ∈ rows) (hb : b ∈ rows)
    (same : a.weak = b.weak) (different : a.truth ≠ b.truth) :
    ¬ ∃ f : Bool → Bool, ∀ r ∈ rows, f r.weak = r.truth := by
  intro ⟨f, h⟩
  have x := h a ha
  have y := h b hb
  rw [same] at x
  exact different (x.symm.trans y)

inductive Decision where
  | authorize | reject | defer
  deriving DecidableEq

/-- Safety on the admitted fiber makes positive progress impossible there
    if it also contains a refuted world. -/
theorem safe_progress_obstruction {rows : List Row} (a b : Row)
    (hb : b ∈ rows) (same : a.weak = b.weak)
    (bad : b.truth = false) (f : Bool → Decision)
    (safe : ∀ r ∈ rows, f r.weak = .authorize → r.truth = true) :
    f a.weak ≠ .authorize := by
  intro p
  rw [same] at p
  have q := safe b hb p
  rw [bad] at q
  cases q

#print axioms collision
#print axioms safe_progress_obstruction
"""
parts=[header]
for name in sorted(data):
    d=data[name];assert d["status"]=="REPLAYED_BOUNDED"
    rows=d["rows"]
    def flag(x):
        assert type(x) is bool
        return str(x).lower()
    literal=",\n  ".join("⟨"+", ".join(flag(r[k]) for k in ("weak","strong","truth"))+"⟩" for r in rows)
    n=len(rows)
    f=d["result"]["proxy"]["false_authorize"]
    parts.append(f"""
def {name}Rows : List Row := [
  {literal}
]

theorem {name}_size : {name}Rows.length = {n} := by decide
theorem {name}_wrong : ({name}Rows.filter (fun r => r.weak && !r.truth)).length = {f} := by decide
theorem {name}_full_correct : {name}Rows.all consistent = true := by decide

theorem {name}_no_weak_decoder :
    ¬ ∃ f : Bool → Bool, ∀ r ∈ {name}Rows, f r.weak = r.truth := by
  apply collision (a := ⟨true, true, true⟩) (b := ⟨true, false, false⟩) <;> decide

theorem {name}_no_safe_authorize (f : Bool → Decision)
    (safe : ∀ r ∈ {name}Rows, f r.weak = .authorize → r.truth = true) :
    f true ≠ .authorize := by
  exact safe_progress_obstruction ⟨true, true, true⟩ ⟨true, false, false⟩
    (by decide) rfl rfl f safe

#print axioms {name}_size
#print axioms {name}_wrong
#print axioms {name}_full_correct
#print axioms {name}_no_weak_decoder
#print axioms {name}_no_safe_authorize
""")
Path("AerospaceCertificate.lean").write_text("\n".join(parts))
