import Instances
open Frontier

def spans (ms alph : List Nat) : Bool :=
  ms.length == 127 && ms.all (fun m => alph.contains m)

theorem allBytes (s : Nat) (ms alph : List Nat) (ws : List Word)
    (ok : cert s alph ws = true) (full : spans ms alph = true)
    (input : List (Fin 127)) :
    ∃ v ∈ ws, ∀ tail : Word,
      run s (input.map (fun i => ms[i.val]! ) ++ tail) = run s (v ++ tail) := by
  simp only [spans, Bool.and_eq_true, beq_iff_eq, List.all_eq_true, List.contains_iff_mem] at full
  apply stop s alph ws ok
  intro a ha
  obtain ⟨i,_,rfl⟩ := List.mem_map.mp ha
  have hi : i.val < ms.length := by rw [full.1]; exact i.isLt
  apply full.2
  simp [getElem!_pos, hi, List.getElem_mem]
#print axioms allBytes
