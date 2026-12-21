import Std
namespace Frontier
abbrev Word := List Nat
def close (s q : Nat) := q ||| ((q &&& s) <<< 1)
def step (s q a : Nat) := close s ((q &&& s) ||| ((q &&& a) <<< 1))
def run (s : Nat) (w : Word) := w.foldl (step s) (close s 1)
def cert (s : Nat) (alphabet : List Nat) (ws : List Word) : Bool :=
  let states := ws.map (run s)
  states.contains (close s 1) &&
    states.all (fun q => alphabet.all (fun a => states.contains (step s q a)))

theorem stop (s : Nat) (alph : List Nat) (ws : List Word)
    (h : cert s alph ws = true) (w : Word) (hw : ∀ a ∈ w, a ∈ alph) :
    ∃ v ∈ ws, ∀ tail : Word, run s (w ++ tail) = run s (v ++ tail) := by
  simp only [cert, Bool.and_eq_true, List.contains_iff_mem, List.all_eq_true] at h
  have reach (xs : Word) (hx : ∀ a ∈ xs, a ∈ alph)
      (q : Nat) (hq : q ∈ ws.map (run s)) :
      xs.foldl (step s) q ∈ ws.map (run s) := by
    induction xs generalizing q with
    | nil => exact hq
    | cons a xs ih =>
      exact ih (fun b hb => hx b (by simp [hb])) _ (h.2 q hq a (hx a (by simp)))
  obtain ⟨v,hv,eq⟩ := List.mem_map.mp (reach w hw _ h.1)
  refine ⟨v,hv,fun tail => ?_⟩
  unfold run at *
  rw [List.foldl_append,List.foldl_append,eq]

theorem noFreeStop (asked : List Word) (u : Word) (hu : u ∉ asked) :
    ∃ f g : Word → Bool, (∀ w ∈ asked, f w = g w) ∧ f u ≠ g u := by
  refine ⟨fun _ => false, fun w => decide (w = u), ?_, by simp⟩
  intro w hw
  have ne : w ≠ u := by intro e; exact hu (e ▸ hw)
  simp [ne]
#print axioms stop
#print axioms noFreeStop
end Frontier

-- Dropping the successor of the first matching character reopens the frontier.
example : Frontier.cert 0 [0,1] [[],[0]] = false := by decide
example : Frontier.cert 0 [0,1] [[],[0],[1]] = true := by decide
