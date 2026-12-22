import Init
namespace Bound
def bits : Nat → List (List Bool)
  | 0 => [[]]
  | n+1 => (bits n).map (false :: ·) ++ (bits n).map (true :: ·)

theorem size (n : Nat) : (bits n).length = 2 ^ n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [bits,ih,Nat.pow_succ]; omega

theorem unique (n : Nat) : (bits n).Nodup := by
  induction n with
  | zero => simp [bits]
  | succ n ih =>
    rw [bits,List.nodup_append]
    refine ⟨?_,?_,?_⟩
    · exact ih.map (false :: ·) (by intro x y h; simpa using h)
    · exact ih.map (true :: ·) (by intro x y h; simpa using h)
    · simp

def box (n : Nat) : Nat → List (List Nat)
  | 0 => [[]]
  | k+1 => (List.range (n+1)).flatMap fun x => (box n k).map (x :: ·)

theorem count (n k : Nat) : (box n k).length = (n+1)^k := by
  induction k with
  | zero => rfl
  | succ k ih =>
    rw [box,List.length_flatMap]
    simp [List.map_const',ih,Nat.pow_succ,Nat.mul_comm]

theorem gap (k : Nat) : ∃ n : Nat, (n+1)^k < 2^n := by
  let p := k+2
  have a : k+2 ≤ 2^p := Nat.le_of_lt (Nat.lt_pow_self (by decide : 1 < 2))
  have b : 2*p+1 ≤ 2^p * 2 := by
    have h : p < 2^p := Nat.lt_pow_self (by decide)
    omega
  let n := 2^(2*p+2)
  have h : (2*p+3)*k < n := by
    have h1 : 2*p+3 ≤ 2^(p+2) := by
      rw [Nat.pow_add]
      omega
    have h2 : k < 2^p := by omega
    have t := Nat.mul_lt_mul_of_pos_left h2 (by exact Nat.pow_pos (by decide : 0 < 2) : 0 < 2^(p+2))
    apply Nat.lt_of_le_of_lt (Nat.mul_le_mul_right k h1)
    rw [← Nat.pow_add,show p+2+p=2*p+2 by omega] at t
    exact t
  have c : n+1 ≤ 2^(2*p+3) := by
    have pos : 0 < n := Nat.pow_pos (by decide)
    rw [Nat.pow_succ]
    omega
  refine ⟨n,Nat.lt_of_le_of_lt (Nat.pow_le_pow_left c k) ?_⟩
  rw [← Nat.pow_mul]
  exact Nat.pow_lt_pow_right (by decide) h

theorem noFixedInventory (k : Nat) (decode : Nat → List Nat → List Bool) :
    ∃ n, ∃ w ∈ bits n, w ∉ (box n k).map (decode n) := by
  obtain ⟨n,h⟩ := gap k
  refine ⟨n,?_⟩
  apply Classical.byContradiction
  intro bad
  have sub : bits n ⊆ (box n k).map (decode n) := by
    intro w hw
    exact Classical.byContradiction fun hx => bad ⟨w,hw,hx⟩
  have le := (unique n).length_le_of_subset sub
  rw [size,List.length_map,count] at le
  omega
#print axioms noFixedInventory
end Bound
