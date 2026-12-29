import Life
namespace Life

-- Exhibit the concrete continuation that realizes the bound in bill.
theorem fixed (p : Rate) (w : List Nat) (n : Nat) (h : w.length ≤ n) :
    switches p w (List.replicate n (decide (p.native < p.generic))) = active p w := by
  induction w generalizing n with
  | nil => simp [active,switches]
  | cons x xs ih =>
    cases n with
    | zero => simp at h
    | succ k =>
      have small : xs.length ≤ k := by simpa using h
      rw [List.replicate_succ,switches,ih k small]
      have a : (if decide (p.native < p.generic) then p.native else p.generic) =
          min p.generic p.native := by simp only [decide_eq_true_eq]; split <;> omega
      rw [a]
      simp only [active,List.sum_cons,Nat.mul_add]
      rw [Nat.mul_comm x]

theorem realizes (p : Rate) (w : List Nat) (delay k : Nat) (h : w.length ≤ k) :
    bill p w delay (List.replicate k (decide (p.native < p.generic))) = cost p w delay := by
  induction w generalizing delay with
  | nil => rfl
  | cons x xs ih =>
    cases delay with
    | zero => rw [bill,cost,fixed p _ k h]
    | succ n =>
      rw [bill,cost,ih n (by simp at h; omega)]

theorem minimum (p : Rate) (w : List Nat) :
    ∃ delay bs, bill p w delay bs = (solve p w).1 ∧
      ∀ n alt, bill p w delay bs ≤ bill p w n alt := by
  refine ⟨(solve p w).2,List.replicate w.length (decide (p.native < p.generic)),?_⟩
  rw [realizes _ _ _ _ (Nat.le_refl _)]
  exact ⟨attained p w,optimal p w⟩
end Life
#print axioms Life.minimum
