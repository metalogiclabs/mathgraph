import Threshold
namespace LocalLimit
open Intent Inquiry Boundary Locality
theorem power (m : Nat) (h : 4 ≤ m) : m*m ≤ 2^m := by
 obtain ⟨r,rfl⟩ := Nat.exists_eq_add_of_le h
 clear h
 induction r with
 | zero => decide
 | succ r ih =>
   rw [← Nat.add_assoc,Nat.pow_succ,Nat.succ_mul,Nat.mul_succ]
   have z := Nat.mul_le_mul_right (4+r) (show 4 ≤ 4+r by omega)
   omega
theorem count (n : Nat) : ways n 0 ≤ n^n := by
 induction n with
 | zero => decide
 | succ n ih =>
   apply Nat.le_trans (Threshold.growth n 0)
   rw [Nat.zero_add,Nat.pow_succ,Nat.mul_comm (n+1)]
   exact Nat.mul_le_mul_right _ (Nat.le_trans ih (Nat.pow_le_pow_left (by omega) _))
def limit (b : Nat) := (2*b+4)*(2*b+2)
theorem under (n b : Nat) (h : limit b ≤ n) :
 ∃ d, ways n 0 ≤ 2^d ∧ d*b < tri n := by
 let m := n / (2*b+2)
 have a : 2*b+4 ≤ m := (Nat.le_div_iff_mul_le (by omega)).mpr h
 have u : m*(2*b+2) ≤ n := Nat.div_mul_le_self _ _
 have v : n < (m+1)*(2*b+2) := by
   apply Nat.lt_of_not_ge
   intro z
   have y : m+1 ≤ m := (Nat.le_div_iff_mul_le (by omega)).mpr z
   omega
 have w := Nat.mul_le_mul_left (m+1) (show 2*b+2 ≤ m-1 by omega)
 have z : (m+1)*(m-1) ≤ m*m := by
   rw [Nat.add_mul,Nat.mul_sub,Nat.mul_one,Nat.one_mul]
   have pos := Nat.mul_le_mul_left m (show 1 ≤ m by omega)
   rw [Nat.mul_one] at pos
   omega
 have e : n ≤ 2^m := Nat.le_trans (Nat.le_of_lt v) (Nat.le_trans w (Nat.le_trans z (power m (by omega))))
 refine ⟨m*n,?_,?_⟩
 · rw [Nat.pow_mul];exact Nat.le_trans (count n) (Nat.pow_le_pow_left e n)
 · rw [Nat.mul_add,← Nat.mul_assoc,Nat.mul_comm m 2,Nat.mul_assoc] at u
   have p := Nat.mul_lt_mul_of_pos_right (show 2*(m*b)+1 < n by omega) (show 0 < n by omega)
   rw [Nat.add_mul,Nat.one_mul,Nat.mul_assoc,Nat.mul_assoc m,Nat.mul_comm b n,← Nat.mul_assoc m] at p
   have q := triangle n
   omega
theorem fixed (n r : Nat) (h : limit (tri r) ≤ n) :
 ∃ d, (∃ bits : RowN n → Fin (2^d), ∀ f g, bits f = bits g → Agree f g) ∧
 ∀ t : Plan n r, (∀ f g, eval f t = eval g t → Agree f g) → d < height t := by
 obtain ⟨d,a,b⟩ := under _ _ h
 refine ⟨d,compact d a,?_⟩
 intro t ht
 exact Nat.lt_of_not_ge (fun e => Nat.not_le.mpr b
   (Nat.le_trans (needed t ht) (Nat.mul_le_mul_right _ e)))
#print axioms fixed
theorem unbounded (n r c : Nat) (h : limit (c * tri r) ≤ n) :
 ∃ d, (∃ bits : RowN n → Fin (2^d), ∀ f g, bits f = bits g → Agree f g) ∧
 ∀ t : Plan n r, (∀ f g, eval f t = eval g t → Agree f g) → d*c < height t := by
 obtain ⟨d,a,b⟩ := under _ _ h
 rw [← Nat.mul_assoc] at b
 refine ⟨d,compact d a,?_⟩
 intro t ht
 exact Nat.lt_of_not_ge (fun e => Nat.not_le.mpr b
   (Nat.le_trans (needed t ht) (Nat.mul_le_mul_right _ e)))
#print axioms unbounded
end LocalLimit
