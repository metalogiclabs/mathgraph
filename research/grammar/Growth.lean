import Generated
import Limit
open Synth
namespace Growth
-- Every binary history is a distinct executable representation.
def code (i : Nat) (b : Bool) := if b then i else 0
def machine (i : Nat) : Bool → Table := if i = 1 then (fun b => if b then path1T else path0T)
                                          else (fun b => if b then text3T else text0T)
def build (i : Nat) : List Bool → Option W
  | [] => some []
  | b::w => (build i w).bind fun v => (emit (machine i b) v.reverse)
def copies (g : Graph) (t : Table) (c : Nat) :=
  (List.range 2).all fun q => lastOut t q == [c] &&
    (List.range 6).all fun a =>
      match edge g q a with
      | none => true
      | some j => nextOut t q a == some ([a],j) && decide (j < 2)

theorem pathCopies (b : Bool) : copies pathG (machine 1 b) (code 1 b) = true := by
  cases b <;> decide +kernel
theorem textCopies (b : Bool) : copies textG (machine 3 b) (code 3 b) = true := by
  cases b <;> decide +kernel

theorem unlimited (i : Nat) (g : Graph) (small : i < 6)
    (h : ∀ b, copies g (machine i b) (code i b) = true)
    (tot : ∀ q : Fin 2, ∀ b, (edge g q.val (code i b)).isSome = true)
    (w : List Bool) : build i w = some (w.map (code i)).reverse := by
  simp only [copies,List.all_eq_true,List.mem_range,Bool.and_eq_true,beq_iff_eq] at h
  have exactRun (xs : List Bool) (b : Bool) : ∃ q : Fin 2,
      run (machine i b) (xs.map (code i)) = some ((xs.map (code i)).reverse,q.val) := by
    induction xs with
    | nil => exact ⟨0,rfl⟩
    | cons a xs ih =>
      obtain ⟨q,eq⟩ := ih
      have lt : code i a < 6 := by cases a <;> simp [code,small]
      have ex := tot q a
      have d := (h b q.val q.isLt).2 (code i a) lt
      cases e : edge g q.val (code i a) with
      | none => simp [e] at ex
      | some j =>
        simp only [e,Bool.and_eq_true,beq_iff_eq,decide_eq_true_eq] at d
        exact ⟨⟨j,d.2⟩,by simp [run,eq,d.1]⟩
  induction w with
  | nil => rfl
  | cons b w ih =>
    obtain ⟨q,eq⟩ := exactRun w b
    simp [build,ih,emit,eq,(h b q.val q.isLt).1]

theorem pathAll (w : List Bool) : build 1 w = some (w.map (code 1)).reverse :=
  unlimited 1 pathG (by decide) pathCopies (by decide +kernel) w
theorem textAll (w : List Bool) : build 3 w = some (w.map (code 3)).reverse :=
  unlimited 3 textG (by decide) textCopies (by decide +kernel) w
#print axioms pathAll
#print axioms textAll
end Growth
