import Language
open Language
namespace Price

-- Reprice the discovered rule while retaining every ordinary pair test.
def menu (g : Nat) := pairs ++ ((added 11).map fun q => (q.1,g)).eraseDups
def check (g : Nat) : Bool :=
  let z := 40 + 2*g
  fits (menu g) 6 worlds z && !(fits (menu g) 6 worlds (z-1))

theorem table : (List.range 11).all check = true := by native_decide

set_option maxHeartbeats 4000000 in
theorem curve (g : Nat) (h : g ≤ 10) :
    Wins (menu g) worlds (40+2*g) ∧
    ∀ d, Wins (menu g) worlds d → 40+2*g ≤ d := by
  have one := List.all_eq_true.mp table g (List.mem_range.mpr (by omega))
  simp only [check,Bool.and_eq_true,Bool.not_eq_true'] at one
  refine ⟨(exactFit (menu g) 6 worlds (40+2*g) (by omega)).mp one.1,?_⟩
  intro d w
  apply Nat.le_of_not_gt
  intro less
  have bad := (exactFit (menu g) 6 worlds (40+2*g-1) (by omega)).mpr
    (weaken w (fun _ m => m) (by omega))
  rw [one.2] at bad
  contradiction

theorem twoReads (d : Nat) (w : Wins (menu 10) worlds d) : 60 ≤ d :=
  (curve 10 (by decide)).2 d w
#print axioms curve
#print axioms twoReads
end Price
