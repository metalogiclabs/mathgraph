import Std

namespace Subject

def transform (n : Nat) : Nat := n

theorem candidateGuarantee : ∀ n : Nat, 0 < n → transform n = n := by
  intro n _
  rfl

end Subject

#print axioms Subject.candidateGuarantee
