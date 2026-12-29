import Std
namespace Observation
-- Exact distances in a common unit, including rational inputs scaled to integers.
theorem nearer (reported candidate truth : Int) (h : reported < candidate) :
    (candidate-truth).natAbs < (reported-truth).natAbs ↔
    reported+candidate < 2*truth := by
  omega

-- Two different command magnitudes cannot map to one common nonzero
-- magnitude via a single positive multiplier. Denominators are cleared.
theorem distinct (a b factor : Nat) (h : a ≠ b) (p : 0 < factor) :
    factor*a ≠ factor*b := by
  intro he
  exact h (Nat.eq_of_mul_eq_mul_left p he)

#print axioms nearer
#print axioms distinct
end Observation
