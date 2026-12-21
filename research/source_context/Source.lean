import Init
namespace Source
-- A period in a residue node is encoded by its predecessor.
inductive Expr where
  | lit (k : Nat)
  | residue (d : Nat)
  | equal (k : Nat)
  | lessThan (k : Nat)
  | node (f : Nat → Nat → Nat → Nat) (a b c : Expr)

def value : Expr → Nat → Nat
  | .lit k, _ => k
  | .residue d, n => n % (d+1)
  | .equal k, n => if n = k then 1 else 0
  | .lessThan k, n => if n < k then 1 else 0
  | .node f a b c, n => f (value a n) (value b n) (value c n)

def cut : Expr → Nat
  | .equal k => k+1
  | .lessThan k => k
  | .node _ a b c => max (cut a) (max (cut b) (cut c))
  | _ => 0

def cycle : Expr → Nat
  | .residue d => d+1
  | .node _ a b c => Nat.lcm (cycle a) (Nat.lcm (cycle b) (cycle c))
  | _ => 1

theorem positive (e : Expr) : 0 < cycle e := by
  induction e with
  | node _ _ _ _ a b c => exact Nat.lcm_pos a (Nat.lcm_pos b c)
  | _ => simp [cycle]

theorem stable (e : Expr) (n t : Nat) (hn : cut e ≤ n) (ht : cycle e ∣ t) :
    value e (n+t) = value e n := by
  induction e with
  | lit => rfl
  | residue d =>
    change d+1 ∣ t at ht
    simp only [value]
    obtain ⟨k,rfl⟩ := ht
    exact Nat.add_mul_mod_self_left _ _ _
  | equal k =>
    simp only [cut] at hn
    simp [value,show n+t ≠ k by omega,show n ≠ k by omega]
  | lessThan k =>
    simp only [cut] at hn
    simp [value,show ¬ n+t < k by omega,show ¬ n < k by omega]
  | node f a b c ia ib ic =>
    simp only [cut] at hn
    simp only [cycle] at ht
    have bc := Nat.dvd_trans (Nat.dvd_lcm_right _ _) ht
    simp only [value, ia (by omega) (Nat.dvd_trans (Nat.dvd_lcm_left _ _) ht),
      ib (by omega) (Nat.dvd_trans (Nat.dvd_lcm_left _ _) bc),
      ic (by omega) (Nat.dvd_trans (Nat.dvd_lcm_right _ _) bc)]

def key (e : Expr) (n : Nat) :=
  if n < cut e then n else cut e + (n-cut e) % cycle e
theorem bounded (e : Expr) (n : Nat) : key e n < cut e + cycle e := by
  have := Nat.mod_lt (n-cut e) (positive e)
  unfold key
  split <;> omega
theorem factors (e : Expr) (n : Nat) : value e n = value e (key e n) := by
  unfold key
  split
  · rfl
  · have h := Nat.mod_add_div (n-cut e) (cycle e)
    have eq := stable e (cut e + (n-cut e)%cycle e)
      (cycle e * ((n-cut e)/cycle e)) (by omega) (Nat.dvd_mul_right _ _)
    rw [show cut e + (n-cut e)%cycle e + cycle e * ((n-cut e)/cycle e) = n by omega] at eq
    exact eq

theorem exhaustive (e : Expr) (P : Nat → Prop)
    (tests : ∀ n, n < cut e + cycle e → P (value e n)) :
    ∀ n, P (value e n) := fun n => (factors e n).symm ▸ tests _ (bounded e n)
#print axioms stable
#print axioms bounded
#print axioms factors
#print axioms exhaustive
end Source
