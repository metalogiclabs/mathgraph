import Std
namespace MathGraph
structure Probe where
  gain : Nat
  cost : Nat
  paid : 0 < cost
def Dominates (x y : Probe) : Prop := y.gain * x.cost ≤ x.gain * y.cost
theorem trans {x y z : Probe} (h : Dominates x y) (k : Dominates y z) :
    Dominates x z := by
  unfold Dominates at *
  apply Nat.le_of_mul_le_mul_right _ y.paid
  calc
    _ = z.gain * y.cost * x.cost := by ac_rfl
    _ ≤ y.gain * z.cost * x.cost := Nat.mul_le_mul_right _ k
    _ = y.gain * x.cost * z.cost := by ac_rfl
    _ ≤ x.gain * y.cost * z.cost := Nat.mul_le_mul_right _ h
    _ = _ := by ac_rfl
def pick (x : Probe) : List Probe → Probe
  | [] => x
  | y :: ys => if x.gain * y.cost < y.gain * x.cost then pick y ys else pick x ys
theorem optimal (x : Probe) (xs : List Probe) :
    pick x xs ∈ x :: xs ∧ ∀ p ∈ x :: xs, Dominates (pick x xs) p := by
  induction xs generalizing x with
  | nil => simp [pick,Dominates]
  | cons y ys ih =>
    rw [pick]
    split
    · rename_i h
      obtain ⟨m,g⟩ := ih y
      refine ⟨List.mem_cons_of_mem _ m, ?_⟩
      intro p hp
      rcases List.mem_cons.mp hp with rfl|t
      · exact trans (g y (by simp)) (Nat.le_of_lt h)
      · exact g p t
    · rename_i h
      obtain ⟨m,g⟩ := ih x
      constructor
      · simp only [List.mem_cons] at m ⊢
        rcases m with l|r
        · exact Or.inl l
        · exact Or.inr (Or.inr r)
      intro p hp
      rcases List.mem_cons.mp hp with rfl|t
      · exact g _ (by simp)
      rcases List.mem_cons.mp t with rfl|u
      · exact trans (g x (by simp)) (Nat.le_of_not_gt h)
      · exact g p (by simp [u])
#print axioms optimal
end MathGraph