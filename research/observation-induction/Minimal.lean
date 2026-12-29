import Std
namespace MathGraph
variable {A B Y : Type}
def Same (f : List A → Y) (a b : A) : Prop :=
  ∀ l r : List A, f (l ++ a :: r) = f (l ++ b :: r)
def ctx (f : List A → Y) (a : A) := fun l r : List A => f (l ++ a :: r)
theorem necessary (f : List A → Y) (e : A → B)
    (d : List B → Y) (exactness : ∀ w, d (w.map e) = f w)
    (a b : A) (h : e a = e b) : Same f a b := by
  intro l r
  rw [← exactness, ← exactness]
  simp [h]
theorem sufficient (f : List A → Y) (e : A → B)
    (safe : ∀ a b, e a = e b → Same f a b)
    (x y : List A) (h : x.map e = y.map e) : f x = f y := by
  suffices g : ∀ l : List A, f (l ++ x) = f (l ++ y) by simpa using g []
  induction x generalizing y with
  | nil => cases y <;> simp_all
  | cons a x ih =>
    cases y with
    | nil => simp at h
    | cons b y =>
      simp only [List.map_cons, List.cons.injEq] at h
      intro l
      rw [safe a b h.1 l x]
      simpa using ih y h.2 (l ++ [b])
theorem coarsest (f : List A → Y) (e : A → B)
    (d : List B → Y) (ok : ∀ w, d (w.map e) = f w) :
    (∀ a b, e a = e b → ctx f a = ctx f b) ∧
    (∀ x y : List A, x.map (ctx f) = y.map (ctx f) → f x = f y) := by
  constructor
  · intro a b h
    funext l r
    exact necessary f e d ok a b h l r
  · apply sufficient
    intro a b h l r
    exact congrFun (congrFun h l) r

-- Any observed distinguishing context forces distinct codes.
theorem lower (f : List A → Y) (e : A → B) (d : List B → Y)
    (ok : ∀ w, d (w.map e) = f w) {n : Nat} (rep : Fin n → A)
    (sep : ∀ i j, i ≠ j → ∃ l r : List A,
      f (l ++ rep i :: r) ≠ f (l ++ rep j :: r)) :
    Function.Injective (fun i => e (rep i)) := by
  intro i j eq
  apply Classical.byContradiction
  intro ne
  obtain ⟨l,r,h⟩ := sep i j ne
  exact h (necessary f e d ok _ _ eq l r)
#print axioms coarsest
#print axioms lower
end MathGraph
