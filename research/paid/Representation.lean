import Std
namespace Representation
abbrev Table := Array Nat
-- Four numbers per row: output, then three target indices.
def read (t : Table) (x : Nat) := t[4*x]?.getD 0
def step (t : Table) (x : Nat) (a : Fin 3) := t[4*x+1+a.val]?.getD 0
def code (m : Table) (x : Nat) := m[x]?.getD 0
def run (t : Table) (x : Nat) : List (Fin 3) → Nat
  | [] => read t x
  | a::w => run t (step t x a) w
def valid (t u m : Table) : Bool :=
  decide (0 < m.size ∧ t.size = 4*m.size ∧ u.size % 4 = 0) &&
  (List.range m.size).all fun x =>
    decide (4*code m x+3 < u.size ∧ read t x = read u (code m x) ∧
      ∀ a : Fin 3, step t x a < m.size ∧
        code m (step t x a) = step u (code m x) a)

theorem adequate {t u m : Table} (ok : valid t u m = true)
    (x : Nat) (hx : x < m.size) (w : List (Fin 3)) :
    run t x w = run u (code m x) w := by
  simp only [valid, Bool.and_eq_true, List.all_eq_true,
    List.mem_range, decide_eq_true_eq] at ok
  induction w generalizing x with
  | nil => exact (ok.2 x hx).2.1
  | cons a w ih =>
    obtain ⟨bound, eq⟩ := (ok.2 x hx).2.2 a
    rw [run, run, ← eq]
    exact ih _ bound

theorem necessary {t u m : Table} (ok : valid t u m = true)
    (x y : Nat) (hx : x < m.size) (hy : y < m.size)
    (w : List (Fin 3)) (diff : run t x w ≠ run t y w) :
    code m x ≠ code m y := by
  intro same
  apply diff
  rw [adequate ok x hx, adequate ok y hy, same]
#print axioms adequate
#print axioms necessary
end Representation
open Representation
def parseRow (s : String) : Table :=
  ((s.trim.splitOn " ").map String.toNat!).toArray
def main : IO Unit := do
  let input ← IO.getStdin
  let mut n := 0
  repeat
    let l ← input.getLine
    if l.isEmpty then break
    let t := parseRow l
    let u := parseRow (← input.getLine)
    let m := parseRow (← input.getLine)
    unless valid t u m do throw (IO.userError "rejected certificate")
    if valid t (u.set! (4*code m 0) (read t 0 + 1)) m then
      throw (IO.userError "accepted output mutant")
    n := n+1
  IO.println s!"CERTIFICATES {n}"
