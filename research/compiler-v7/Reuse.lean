import Std
namespace V7
-- A dense coefficient vector acts on intensity samples. Inputs containing
-- just zero and one already separate every two distinct fixed-length rows.
abbrev Row := List Int
def dot : Row → List Int → Int
  | a :: as, x :: xs => a*x + dot as xs
  | _, _ => 0
def binary (xs : List Int) := ∀ x ∈ xs, x = 0 ∨ x = 1
def same (a b : Row) := ∀ xs, binary xs → dot a xs = dot b xs

theorem exact (a b : Row) (width : a.length = b.length) : same a b ↔ a = b := by
  refine ⟨?_, by rintro rfl xs _; rfl⟩
  induction a generalizing b with
  | nil => cases b <;> simp_all
  | cons u us ih =>
    cases b with
    | nil => simp at width
    | cons v vs =>
      intro h
      have one := h [1] (by simp [binary])
      have head : u = v := by simpa [dot] using one
      have tail : same us vs := by
        intro xs ok
        have m := h (0 :: xs) (by simp [binary] at ok ⊢; exact ok)
        simpa [dot] using m
      rw [head, ih vs (by simpa using width) tail]

-- The context includes the ABI, target and compiler contract for native facts.
-- Equality of context is an explicit premise for native reuse.
structure Key where
  context : Nat
  coeff : Row
  deriving DecidableEq

def compatible (a b : Key) := a.context = b.context ∧
  a.coeff.length = b.coeff.length ∧ same a.coeff b.coeff

theorem key_exact (a b : Key) : compatible a b ↔ a = b := by
  constructor
  · rintro ⟨c,w,h⟩
    have e := (exact _ _ w).mp h
    cases a; cases b; simp_all
  · rintro rfl
    exact ⟨rfl,rfl,(exact _ _ rfl).mpr rfl⟩

-- One payment installs one missing fact, with no eviction. Order is arbitrary.
variable {α : Type} [DecidableEq α]
def delta (known : List α) : List α → List α
  | [] => []
  | x :: xs => if x ∈ known then delta known xs else x :: delta (x::known) xs

theorem missing (known xs : List α) (y : α) :
    y ∈ delta known xs ↔ y ∈ xs ∧ y ∉ known := by
  induction xs generalizing known with
  | nil => simp [delta]
  | cons x xs ih =>
    rw [delta]
    split <;> simp only [List.mem_cons,ih] <;> grind

theorem unique (known xs : List α) : (delta known xs).Nodup := by
  induction xs generalizing known with
  | nil => simp [delta]
  | cons x xs ih =>
    rw [delta]
    split
    · exact ih _
    · exact List.nodup_cons.mpr ⟨by simp [missing],ih _⟩

theorem card (a b : List α) (nd : a.Nodup) (inc : ∀ x ∈ a, x ∈ b) :
    a.length ≤ b.length := by
  induction a generalizing b with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨left,right,rfl⟩ := List.append_of_mem (inc x (by simp))
    obtain ⟨hx,hn⟩ := List.nodup_cons.mp nd
    have sub : ∀ y ∈ xs, y ∈ left ++ right := by
      intro y hy
      have h := inc y (by simp [hy])
      simp only [List.mem_append,List.mem_cons] at h ⊢
      grind
    have m := ih (left ++ right) hn sub
    simp only [List.length_append,List.length_cons] at m ⊢
    omega

def covers (known need paid : List α) :=
  ∀ x ∈ need, x ∈ known ∨ x ∈ paid
theorem sufficient (known need : List α) : covers known need (delta known need) := by
  intro x hx
  rw [missing]
  grind
theorem minimum (known need paid : List α) (ok : covers known need paid) :
    (delta known need).length ≤ paid.length := by
  apply card _ _ (unique _ _)
  intro x hx
  obtain ⟨h,m⟩ := (missing _ _ _).mp hx
  exact (ok x h).resolve_left m
end V7
#print axioms V7.key_exact
#print axioms V7.sufficient
#print axioms V7.minimum
