import Adaptive
namespace Bound
abbrev C := Nat → Nat
abbrev E := List (Nat × Nat)
def Agree (n : Nat) (x y : C) := ∀ i < n, ∀ j < n, (x i = x j ↔ y i = y j)
def OK (e : E) (x : C) := ∀ z ∈ e, x z.1 ≠ x z.2
def Wide (n : Nat) (e : E) (m : Nat) :=
  ∃ x : Fin m → C, (∀ i, OK e (x i)) ∧ ∀ i j, Agree n (x i) (x j) → i = j
def link (e : E) (i j : Nat) := (i,j) ∈ e ∨ (j,i) ∈ e
instance (e : E) (i j : Nat) : Decidable (link e i j) := by unfold link;infer_instance
structure Move (n : Nat) (e : E) (k : Nat) (b : E) (p : C) : Prop where
  onto : ∀ i < k, ∃ j < n, p j = i
  edges : ∀ z ∈ e, link b (p z.1) (p z.2)

variable {n m k u v : Nat} {e a b : E} {p q x y : C}
theorem pull (r : OK b x) (l : link b u v) : x u ≠ x v := by
  rcases l with h|h
  · exact r _ h
  · exact Ne.symm (r _ h)
theorem Move.valid (h : Move n e k b p) (r : OK b x) : OK e (x ∘ p) :=
  fun z hz => @pull (p z.1) (p z.2) b x r (h.edges z hz)
theorem Move.back (h : Move n e k b p) (r : Agree n (x ∘ p) (y ∘ p)) :
    Agree k x y := by
  intro i hi j hj
  obtain ⟨s,hs,rfl⟩ := h.onto i hi
  obtain ⟨t,ht,rfl⟩ := h.onto j hj
  exact r s hs t ht
theorem singleton (h : ∀ z ∈ e, z.1 ≠ z.2) : Wide n e 1 :=
  ⟨fun _ => id,fun _ => h,fun i j _ => Fin.ext (by omega)⟩

theorem split (pa : Move n e k a p) (qb : Move n e m b q)
    (s t : Nat) (hs : s < n) (ht : t < n) (hp : p s = p t) (hq : link b (q s) (q t))
    (la : Wide k a u) (lb : Wide m b v) : Wide n e (u+v) := by
  obtain ⟨f,fy,fi⟩ := la
  obtain ⟨g,gy,gi⟩ := lb
  let code (i : Fin (u+v)) : C :=
    if h : i.val < u then f ⟨i.val,h⟩ ∘ p else g ⟨i.val-u,by omega⟩ ∘ q
  refine ⟨code,?_,?_⟩
  · intro i
    unfold code
    split
    · exact pa.valid (fy _)
    · exact qb.valid (gy _)
  · intro i j eq
    unfold code at eq
    split at eq <;> split at eq
    · have h := congrArg Fin.val (fi _ _ (pa.back eq))
      exact Fin.ext h
    · exact False.elim (pull (gy _) hq ((eq s hs t ht).mp (by simp [hp])))
    · exact False.elim (pull (gy _) hq ((eq s hs t ht).mpr (by simp [hp])))
    · have h := congrArg Fin.val (gi _ _ (qb.back eq))
      simp only at h
      omega

end Bound
