import Inquiry

namespace Authority
-- General lower bounds. No finiteness of the carrier is needed.
-- A policy on graph shapes assigns labels. Equality is equality of labels.
-- Restricting candidate shapes to Fin n gives one necessary experiment
-- per unordered pair if no cross-shape equality rule has been supplied.
variable {X : Type}
def agrees (ask : X → X → Prop) (u v : X → X) :=
  ∀ a b, ask a b → (u a = u b ↔ v a = v b)

theorem pairs (ask : X → X → Prop) :
    (∀ u v, agrees ask u v → ∀ x y, u x = u y ↔ v x = v y) ↔
      ∀ a b, a ≠ b → ask a b ∨ ask b a := by
  classical
  constructor
  · intro enough a b ab
    apply Classical.byContradiction
    intro absent
    let merge := fun x : X => if x = b then a else x
    have h : agrees ask id merge := by
      intro x y test
      change x = y ↔ (if x = b then a else x) = (if y = b then a else y)
      split <;> split <;> grind
    apply ab
    exact (enough id merge h a b).mpr (by simp [merge,ab])
  · intro complete u v h x y
    by_cases e : x = y
    · simp [e]
    rcases complete x y e with q | q
    · exact h x y q
    · exact ⟨fun a => ((h y x q).mp a.symm).symm,
             fun a => ((h y x q).mpr a.symm).symm⟩

-- For an independently selectable sign on each designated input, no
-- omitted input can be inferred. A uniform tie-breaking law changes
-- this hypothesis space.
theorem choices (keep : X → Prop) :
    (∀ u v : X → Bool, (∀ x, keep x → u x = v x) → u = v) ↔
      ∀ x, keep x := by
  classical
  constructor
  · intro h x
    apply Classical.byContradiction
    intro absent
    have eq := h (fun _ => false) (fun y => decide (x = y)) (by
      intro y hy
      have d : x ≠ y := fun e => absent (e.symm ▸ hy)
      simp [d])
    have := congrFun eq x
    simp at this
  · exact fun h u v same => funext fun x => same x (h x)
#print axioms pairs
#print axioms choices
end Authority
