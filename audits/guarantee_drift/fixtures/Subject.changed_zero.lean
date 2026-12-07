import Std

namespace Subject

def transform (n : Nat) : Nat := if n = 0 then 1 else n

theorem candidateGuarantee : ∀ n : Nat, 0 < n → transform n = n := by
  intro n positive
  simp [transform, Nat.ne_of_gt positive]

end Subject

#print axioms Subject.candidateGuarantee
