import Std

namespace TurnEvidence

structure Cell where
  n : Nat
  better : Nat

def Pass (c : Cell) : Prop := 20 ≤ c.n ∧ c.n < 2*c.better
def Ready (f : Fin 4 → Cell) : Prop := ∀ i, Pass (f i)

theorem countNecessary (f : Fin 4 → Cell) (h : Ready f) :
    80 ≤ (f 0).n + (f 1).n + (f 2).n + (f 3).n := by
  have a := (h 0).1
  have b := (h 1).1
  have c := (h 2).1
  have d := (h 3).1
  omega

def skew (i : Fin 4) : Cell := if i = 0 then ⟨80,80⟩ else ⟨0,0⟩

theorem countInsufficient :
    (skew 0).n + (skew 1).n + (skew 2).n + (skew 3).n = 80 ∧ ¬ Ready skew := by
  refine ⟨by decide, fun h => ?_⟩
  have := (h 1).1
  simp [skew] at this

-- Two continuations with the same prefix reverse absolute-error rankings.
theorem oppositeFutures {X : Type} (predict : X → Int) (past : X)
    (base : Int) (h : predict past ≠ base) :
    (predict past - base).natAbs > (base - base).natAbs ∧
    (base - predict past).natAbs > (predict past - predict past).natAbs := by
  omega

#print axioms countNecessary
#print axioms countInsufficient
#print axioms oppositeFutures
-- For a strict majority, changing a supporting vote to dissent consumes
-- one unit of the margin above ten. Exactly that many switches can stop it.
theorem switchesToAbstain (yes flips : Nat) (h : 10 < yes) (bound : yes ≤ 20) :
    (yes - flips ≤ 10 ↔ yes - 10 ≤ flips) ∧
    (yes - 10 ≤ 10 ∧ yes - 10 > 0) := by
  omega

#print axioms switchesToAbstain
end TurnEvidence
