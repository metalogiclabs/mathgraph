import Auto
namespace Inquiry
variable {n : Nat}
abbrev Row (n : Nat) := Nat × (Fin n → Nat)
def extend (r : Row n) (i : Nat) : Row (n+1) :=
  (max r.1 (i+1), Fin.cases i r.2)
def worlds : (m : Nat) → List (Row m)
  | 0 => [(0,fun _ => 0)]
  | m+1 => (worlds m).flatMap fun r => (List.range (r.1+1)).map (extend r)
def Agree {A B : Type} (f : Fin n → A) (g : Fin n → B) :=
  ∀ i j, f i = f j ↔ g i = g j
theorem complete {A : Type} (f : Fin n → A) :
    ∃ r ∈ worlds n, (∀ i, r.2 i < r.1) ∧ Agree f r.2 := by
  classical
  induction n with
  | zero => exact ⟨_,List.mem_cons_self,fun i => Fin.elim0 i,fun i => Fin.elim0 i⟩
  | succ n ih =>
    obtain ⟨r,hr,b,h⟩ := ih (fun i => f i.succ)
    have step : ∃ x ≤ r.1, ∀ j : Fin n, f 0 = f j.succ ↔ x = r.2 j := by
      by_cases ex : ∃ i : Fin n, f 0 = f i.succ
      · obtain ⟨i,hi⟩ := ex
        exact ⟨r.2 i,Nat.le_of_lt (b i),fun j => by rw [hi]; exact h i j⟩
      · exact ⟨r.1, Nat.le_refl _, fun j =>
          ⟨fun t => False.elim (ex ⟨j,t⟩),fun t => False.elim ((Nat.ne_of_lt (b j)) t.symm)⟩⟩
    obtain ⟨x,hx,hj⟩ := step
    refine ⟨extend r x,List.mem_flatMap.mpr ⟨r,hr,List.mem_map.mpr
      ⟨x,List.mem_range.mpr (by omega),rfl⟩⟩,?_,?_⟩
    · intro i
      cases i using Fin.cases with
      | zero => simp [extend];omega
      | succ j => simp only [extend,Fin.cases_succ];have := b j;omega
    · intro i j
      cases i using Fin.cases <;> cases j using Fin.cases <;> simp only [extend,Fin.cases_zero,Fin.cases_succ]
      · exact hj _
      · rw [eq_comm, hj, eq_comm]
      · exact h _ _
end Inquiry
