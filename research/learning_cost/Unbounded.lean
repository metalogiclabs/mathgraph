import Init
namespace Unbounded
-- A finite unary counter saturates at k. Test input n denotes n copies of the same letter.
def counter (k : Nat) (n : Nat) : Fin (k+1) := ⟨min k n, by omega⟩
def advance {k : Nat} (q : Fin (k+1)) := counter k (q.val+1)
theorem step (k n : Nat) : counter k (n+1) = advance (counter k n) := by
  apply Fin.ext
  simp only [advance,counter]
  omega
def trace (k n : Nat) : List Bool :=
  (List.range n).map (fun i => decide ((counter k i).val = k))
def silent (n : Nat) : List Bool := (List.range n).map (fun _ => false)
theorem noFiniteCertificate (xs : List Nat) :
    ∃ k, (∀ n ∈ xs, trace k n = silent n) ∧ trace k (k+1) ≠ silent (k+1) := by
  let k := xs.sum
  refine ⟨k, ?_, ?_⟩
  · intro n hn
    have h : n ≤ k := by
      unfold k
      induction xs with
      | nil => contradiction
      | cons a l ih =>
        rw [List.sum_cons]
        rcases List.mem_cons.mp hn with rfl | hm
        · omega
        · have := ih hm
          omega
    apply List.map_congr_left
    intro i hi
    have t := List.mem_range.mp hi
    simp [counter, Nat.min_eq_right (show i ≤ k by omega), show i ≠ k by omega]
  · intro e
    have yes : true ∈ trace k (k+1) := by
      exact List.mem_map.mpr ⟨k,List.mem_range.mpr (by omega),by simp [counter]⟩
    rw [e] at yes
    simp [silent] at yes
#print axioms step
#print axioms noFiniteCertificate
end Unbounded
