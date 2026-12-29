import Std
namespace EvidenceContract

/-- Preservation of every downstream predicate is equivalent to preserving
    distinctions between source records in the declared domain. -/
theorem all_predicates_iff_injective {A B : Type} (encode : A → B) :
    (∀ (q : A → Prop) a b, encode a = encode b → (q a ↔ q b)) ↔
    (∀ a b, encode a = encode b → a = b) := by
  constructor
  · intro h a b hab
    exact ((h (fun x => x = a) a b hab).mp rfl).symm
  · intro h q a b hab
    rw [h a b hab]

/-- For unconstrained finite rows, every row observation is preserved
    exactly when no position is omitted. -/
theorem complete_mask_iff {n : Nat} (mask : Fin n → Bool) :
    (∀ a b : Fin n → Bool, (∀ i, mask i = true → a i = b i) → a = b) ↔
    (∀ i, mask i = true) := by
  constructor
  · intro h i
    by_cases seen : mask i = true
    · exact seen
    · have same : ∀ j, mask j = true →
          (fun _ : Fin n => false) j = (fun k : Fin n => decide (k = i)) j := by
        intro j hj
        have ne : j ≠ i := by
          intro e
          subst j
          exact seen hj
        simp [ne]
      have eq := h (fun _ => false) (fun k => decide (k = i)) same
      have at_i := congrFun eq i
      simp at at_i
  · intro h a b eq
    funext i
    exact eq i (h i)

inductive Validity where
  | notRecorded
  | invalid
  | valid
  deriving DecidableEq

theorem validity_collapse_not_injective :
    ¬ (∀ a b : Validity, (fun _ : Validity => Validity.valid) a =
        (fun _ : Validity => Validity.valid) b → a = b) := by
  intro h
  have bad := h Validity.notRecorded Validity.invalid rfl
  cases bad

#print axioms all_predicates_iff_injective
#print axioms complete_mask_iff
#print axioms validity_collapse_not_injective
end EvidenceContract
