import Std

namespace Subject

def transform (n : Nat) : Nat := n

theorem candidateGuarantee : ∀ n : Nat, transform n = n := by
  intro n
  rfl

end Subject

#print axioms Subject.candidateGuarantee
