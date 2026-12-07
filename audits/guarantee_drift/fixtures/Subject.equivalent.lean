import Std

namespace Subject

def transform (n : Nat) : Nat := n + 0

theorem candidateGuarantee : ∀ value : Nat, transform value = value + 0 := by
  intro value
  rfl

end Subject

#print axioms Subject.candidateGuarantee
