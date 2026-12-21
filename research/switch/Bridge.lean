import Switch
namespace Switch
-- Empty/single-child content rules, over internally valid nonempty blocks.
def walk (base : Bool → Prop) (join : Bool → Bool → Prop) : W → Prop
  | [] => True
  | [x] => base x
  | x::y::xs => join x y ∧ walk base join (y::xs)

theorem reduceWalk (b : Bool → Prop) (j : Bool → Bool → Prop)
    (s l : Bool) (hb : ∀ x, b x ↔ s = true) (hj : ∀ x y, j x y ↔ l = true) (u : W) :
    walk b j u ↔ (u = [] ∨ s = true ∧ (l = true ∨ u.length = 1)) := by
  induction u with
  | nil => simp [walk]
  | cons x xs ih =>
    cases xs with
    | nil => simp [walk,hb]
    | cons y ys =>
      rw [walk,ih,hj]
      simp
      exact ⟨fun h => ⟨h.2.1,h.1⟩,fun h => ⟨h.2,h.1,Or.inl h.2⟩⟩

def accept (b : Bool → Prop) (j : Bool → Bool → Prop) (two : Bool) (u v : W) :=
  permitted two u ∧ walk b j u ∧ v = u.reverse

theorem transfer (b : Bool → Prop) (j : Bool → Bool → Prop)
    (s l t : Bool) (hb : ∀ x, b x ↔ s = true) (hj : ∀ x y, j x y ↔ l = true)
    (ht : t = true → s = true ∧ l = true) (u v : W) :
    predicts s (choose s l t) u v ↔ accept b j t u v := by
  rw [adequate s l t ht,accept,reduceWalk b j s l hb hj]
  rfl

structure Slice where
  edges : List Nat
  ends : Nat
  core : List Nat
  a : List Nat
  b : List Nat
def edge (e : Slice) (x y : Nat) := (e.edges.getD x 0).testBit y
def path (e : Slice) : List Nat → Bool
  | [] => false
  | [_] => true
  | x::y::xs => edge e x y && path e (y::xs)
def block (e : Slice) (x : Bool) := if x then e.b else e.a
def fits (e : Slice) (x : Bool) := path e (block e x ++ e.core) = true
def joins (e : Slice) (x y : Bool) := path e (block e x ++ block e y) = true
def valid (e : Slice) (s l t : Bool) :=
  path e e.core = true ∧ e.ends.testBit (e.core.getLastD 0) = true ∧
  path e e.a = true ∧ path e e.b = true ∧ e.a.length = e.b.length ∧
  (e.a != e.b) = t ∧ (t = true → s = true ∧ l = true) ∧
  (∀ x, fits e x ↔ s = true) ∧ (∀ x y, joins e x y ↔ l = true)
instance (e : Slice) (s l t : Bool) : Decidable (valid e s l t) := by
  unfold valid fits joins
  infer_instance
theorem checked (e : Slice) (s l t : Bool) (ok : valid e s l t) (u v : W) :
    predicts s (choose s l t) u v ↔ accept (fits e) (joins e) t u v := by
  obtain ⟨_,_,_,_,_,_,ht,hb,hj⟩ := ok
  exact transfer _ _ _ _ _ hb hj ht u v
#print axioms checked
end Switch
