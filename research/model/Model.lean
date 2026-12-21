import Std
abbrev Machine := List (Nat × List Nat)
def out (m : Machine) (s : Nat) := (m.getD s (0,[])).1
def step (m : Machine) (s a : Nat) := (m.getD s (0,[])).2.getD a 0
def run (m : Machine) (s : Nat) : List Nat → Nat
  | [] => out m s
  | a::xs => run m (step m s a) xs
def check (m n : Machine) (k : Nat) (r : List (Nat × Nat)) :=
  r.contains (0,0) && r.all fun p =>
    out m p.1 == out n p.2 && (List.range k).all fun a =>
      r.contains (step m p.1 a, step n p.2 a)

theorem equivalent (m n : Machine) (k : Nat) (r : List (Nat × Nat))
    (h : check m n k r = true) (w : List Nat) (hw : ∀ a ∈ w, a < k) :
    run m 0 w = run n 0 w := by
  simp only [check, Bool.and_eq_true, List.contains_iff_mem, List.all_eq_true,
    beq_iff_eq, List.mem_range] at h
  suffices ∀ p ∈ r, run m p.1 w = run n p.2 w from this _ h.1
  induction w with
  | nil => exact fun p hp => (h.2 p hp).1
  | cons a w ih =>
    intro p hp
    exact ih (fun b hb => hw b (by simp [hb])) _ ((h.2 p hp).2 a (hw a (by simp)))
#print axioms equivalent
