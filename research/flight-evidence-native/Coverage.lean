import Std

namespace FlightEvidence

/-- Every upper-threshold verdict determines the exact maximum in this discrete model. -/
theorem threshold_equiv_iff_eq (a b : Nat) :
    (∀ t, a ≤ t ↔ b ≤ t) ↔ a = b := by
  constructor
  · intro h
    exact Nat.le_antisymm ((h b).mpr (Nat.le_refl b)) ((h a).mp (Nat.le_refl a))
  · intro h
    subst b
    intro t
    rfl

/-- Window-wise maxima are the coarsest sufficient distinction for all window/threshold queries. -/
theorem window_equiv_iff_eq {n : Nat} (a b : Fin n → Nat) :
    (∀ i t, a i ≤ t ↔ b i ≤ t) ↔ a = b := by
  constructor
  · intro h
    funext i
    exact (threshold_equiv_iff_eq (a i) (b i)).mp (h i)
  · intro h
    subst b
    intro i t
    rfl

/-- An omitted row leaves two compatible completions on opposite sides of a bound.
This is an evidence-domain result, not a dynamical model of flight. -/
theorem omission_ambiguity {n : Nat} (mask : Fin n → Bool) (i : Fin n)
    (missing : mask i = false) (t : Nat) :
    ∃ a b : Fin n → Nat,
      (∀ j, mask j = true → a j = b j) ∧
      (∀ j, a j ≤ t) ∧
      ¬ (∀ j, b j ≤ t) := by
  let a : Fin n → Nat := fun _ => 0
  let b : Fin n → Nat := fun j => if j = i then t + 1 else 0
  refine ⟨a, b, ?_, ?_, ?_⟩
  · intro j seen
    have neq : j ≠ i := by
      intro h
      subst j
      rw [missing] at seen
      contradiction
    simp [a, b, neq]
  · intro j
    exact Nat.zero_le t
  · intro h
    have impossible : t + 1 ≤ t := by simpa [b] using h i
    omega

#print axioms threshold_equiv_iff_eq
#print axioms window_equiv_iff_eq
#print axioms omission_ambiguity
end FlightEvidence
