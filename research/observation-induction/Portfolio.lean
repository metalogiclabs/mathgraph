import Std
namespace Portfolio
-- b records five-probe blocks above the guaranteed two blocks per domain.
abbrev B := Fin 11
abbrev K := Fin 7
def Layer (value : K → Nat) (prev next : B → Nat) : Prop :=
  ∀ b : B, ∀ k : K, b.val+k.val ≤ 10 →
    prev b + value k ≤ next (b + ⟨k.val,by omega⟩)
instance (v : K → Nat) (p q : B → Nat) : Decidable (Layer v p q) := by
  unfold Layer
  infer_instance

def Feasible (a b c d e : K) := a.val+b.val+c.val+d.val+e.val = 10
def score (f g h i j : K → Nat) (a b c d e : K) :=
  f a + g b + h c + i d + j e

theorem upper (f g h i j : K → Nat) (p q r s t : B → Nat)
    (l1 : Layer f (fun _ => 0) p) (l2 : Layer g p q) (l3 : Layer h q r)
    (l4 : Layer i r s) (l5 : Layer j s t)
    (a b c d e : K) (ok : Feasible a b c d e) :
    score f g h i j a b c d e ≤ t 10 := by
  unfold Feasible at ok
  have go (v : K → Nat) (x y : B → Nat) (l : Layer v x y)
      (u : Nat) (k : K) (bound : u+k.val ≤ 10) :
      x ⟨u,by omega⟩ + v k ≤ y ⟨u+k.val,by omega⟩ := by
    have eq : (⟨u,by omega⟩ : B) + ⟨k.val,by omega⟩ = ⟨u+k.val,by omega⟩ :=
      Fin.ext (Nat.mod_eq_of_lt (by omega))
    rw [← eq]
    exact l _ _ bound
  have h1 := go _ _ _ l1 0 a (by omega)
  simp only [Nat.zero_add] at h1
  have h2 := go _ _ _ l2 a.val b (by omega)
  have h3 := go _ _ _ l3 (a.val+b.val) c (by omega)
  have h4 := go _ _ _ l4 (a.val+b.val+c.val) d (by omega)
  have h5 := go _ _ _ l5 (a.val+b.val+c.val+d.val) e (by omega)
  have eq : (⟨a.val+b.val+c.val+d.val+e.val,by omega⟩ : B) = 10 := Fin.ext ok
  rw [eq] at h5
  unfold score
  omega
#print axioms upper
end Portfolio
