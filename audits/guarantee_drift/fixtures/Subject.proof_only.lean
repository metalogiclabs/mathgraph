import Std

namespace Subject

def transform (n : Nat) : Nat := n

theorem candidateGuarantee : ∀ n : Nat, transform n = n := by
  intro value
  exact Eq.refl value

end Subject

#print axioms Subject.candidateGuarantee
