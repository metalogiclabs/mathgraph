import Generated
open Synth
namespace Child
-- The memory is stored newest first. A contextual effect acts nearest the cursor first.
abbrev Good (w : W) := (∀ x ∈ w, x < 3) ∧ (readState pathG w).isSome = true
def act (x : Nat) (xs : W) : W :=
  match x with
  | 0 => 0::xs
  | 1 => 1::xs
  | 2 => xs.tail
  | _ => xs
def meaning (w xs : W) := w.foldr act xs
def advance (t : Table) (w : W) := (emit t w).map List.reverse

theorem update (t : Table) (first : W) (last : List W) (ns : List Node) (x : Nat)
    (cert : check pathG t first last ns 4 = true)
    (z : (first.reverse = [x] ∧ x < 3) ∨ (x = 3 ∧ first = []))
    (casesOk : ∀ a : Fin 3, (last.getD a.val []).reverse =
      if x = 3 then [a.val] else if x = 2 ∧ a.val < 2 then [] else [x,a.val])
    (hx : x < 4) (w : W) (hw : Good w) :
    ∃ v, advance t w = some v ∧ Good v ∧ ∀ input, meaning v input = act x (meaning w input) := by
  obtain ⟨out,valid⟩ := sound _ _ _ _ _ _ cert w
    (fun a ha => Nat.lt_trans (hw.1 a ha) (by decide)) hw.2
  refine ⟨_, by unfold advance; rw [out]; rfl, ⟨?_,valid⟩,?_⟩
  · cases w with
    | nil =>
      change ∀ a ∈ first.reverse, a < 3
      rcases z with ⟨hz,hlt⟩|⟨_,hz⟩
      · simp [hz,hlt]
      · simp [hz]
    | cons a w =>
      have ha := hw.1 a (by simp)

      have hs := casesOk ⟨a,ha⟩
      simp only [ref,List.reverse_append,List.reverse_reverse,hs]
      split
      · exact hw.1
      · split
        · exact fun b hb => hw.1 b (List.mem_cons.mpr (Or.inr hb))
        · intro b hb
          change b ∈ x :: a :: w at hb
          rcases List.mem_cons.mp hb with h | h
          · omega
          · exact hw.1 b h
  · intro input
    cases w with
    | nil =>
      rcases z with ⟨hz,hlt⟩|⟨rfl,hz⟩
      · simp [ref,hz,meaning]
      · simp [ref,hz,meaning,act]
    | cons a w =>
      have ha := hw.1 a (by simp)
      have hs := casesOk ⟨a,ha⟩
      simp only [ref,List.reverse_append,List.reverse_reverse,hs]
      have ax : a = 0 ∨ a = 1 ∨ a = 2 := by omega
      have xx : x = 0 ∨ x = 1 ∨ x = 2 ∨ x = 3 := by omega
      rcases ax with rfl|rfl|rfl <;> rcases xx with rfl|rfl|rfl|rfl <;> rfl
