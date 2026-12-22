import Std
namespace Discovery

def decode (a : Nat) (p q : Nat → Nat) : Nat → Nat
  | 0 => a
  | n+1 => decode a p q n * p n / q n

theorem exactDecode (f p q : Nat → Nat) (pos : ∀ n, 0 < q n)
    (law : ∀ n, f (n+1) * q n = f n * p n) :
    decode (f 0) p q = f := by
  funext n
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [decode, ih, ← law n, Nat.mul_div_cancel _ (pos n)]

theorem polynomialStep (f p : Nat → Nat) (law : ∀ n, f (n+1) = f n * p n) :
    decode (f 0) p (fun _ => 1) = f :=
  exactDecode _ _ _ (fun _ => Nat.zero_lt_one) (by simpa using law)

def twice (a b : Nat) (p q : Nat → Nat) : Nat → Nat
  | 0 => a
  | 1 => b
  | n+2 => (twice a b p q (n+1))^2 * p n / (twice a b p q n * q n)

theorem secondStep (f p q : Nat → Nat) (pos : ∀ n, 0 < f n * q n)
    (law : ∀ n, f (n+2) * (f n * q n) = f (n+1)^2 * p n) :
    twice (f 0) (f 1) p q = f := by
  have pair (n : Nat) : twice (f 0) (f 1) p q n = f n ∧
      twice (f 0) (f 1) p q (n+1) = f (n+1) := by
    induction n with
    | zero => exact ⟨rfl,rfl⟩
    | succ n ih =>
      refine ⟨ih.2, ?_⟩
      rw [twice, ih.2, ih.1, ← law n, Nat.mul_div_cancel _ (pos n)]
  exact funext fun n => (pair n).1

#print axioms polynomialStep
#print axioms exactDecode
#print axioms secondStep
end Discovery
