import Boundary
import Optimal
namespace Twelve
open Inquiry
abbrev X := Fin 12
abbrev Q := X × X × X

def path : Tree 12 → List Q
 | .leaf _ => []
 | .ask a b c s u v => (a,b,c) :: (if s.contains (key a b c) then path u else path v)
theorem lim (t : Tree 12) : (path t).length ≤ t.depth := by
  induction t with
  | leaf => simp [path]
  | ask a b c s u v hu hv =>
    simp only [path,List.length_cons,Tree.depth]
    split <;> omega

def rest (i : X) (q : Q) : List X :=
  if i = q.1 then [q.2.1,q.2.2] else if i = q.2.1 then [q.1,q.2.2] else
  if i = q.2.2 then [q.1,q.2.1] else []

def merge (i j x : X) := if x = i then j else x
theorem miss (i j a b c : X) (ne : i ≠ j) (h : j ∉ rest i (a,b,c)) :
    key (merge i j a) (merge i j b) (merge i j c) = key a b c := by
  by_cases ha : i = a <;> by_cases hb : i = b <;> by_cases hc : i = c <;>
    simp_all [rest,merge,key,eq_comm]

theorem unchanged (i j : X) (ne : i ≠ j) (t : Tree 12)
    (h : j ∉ (path t).flatMap (rest i)) : read (merge i j) t = read id t := by
  induction t with
  | leaf => rfl
  | ask a b c s u v hu hv =>
    rw [path,List.flatMap_cons] at h
    have z := miss i j a b c ne (fun e => h (List.mem_append.mpr (.inl e)))
    simp only [Inquiry.read,z,id]
    have m := fun e => h (List.mem_append.mpr (.inr e))
    split at m <;> rename_i g <;> simp only [g, if_true, if_false] <;> first | exact hu m | exact hv m

def total (l : List Q) := (l.flatMap (rest 0)).length + (l.flatMap (rest 1)).length + (l.flatMap (rest 2)).length + (l.flatMap (rest 3)).length + (l.flatMap (rest 4)).length + (l.flatMap (rest 5)).length + (l.flatMap (rest 6)).length + (l.flatMap (rest 7)).length + (l.flatMap (rest 8)).length + (l.flatMap (rest 9)).length + (l.flatMap (rest 10)).length + (l.flatMap (rest 11)).length
def amount (q : Q) := (rest 0 q).length + (rest 1 q).length + (rest 2 q).length + (rest 3 q).length + (rest 4 q).length + (rest 5 q).length + (rest 6 q).length + (rest 7 q).length + (rest 8 q).length + (rest 9 q).length + (rest 10 q).length + (rest 11 q).length
theorem each : ∀ a b c : X, amount (a,b,c) ≤ 6 := by decide +kernel
theorem bound (l : List Q) : total l ≤ 6*l.length := by
  induction l with
  | nil => simp [total]
  | cons q l ih =>
    have t : amount q ≤ 6 := each q.1 q.2.1 q.2.2
    unfold amount at t
    unfold total at *
    simp only [List.flatMap_cons,List.length_append,List.length_cons]
    omega

theorem evenCount (i : X) (l : List Q) :
    ∃ m, (l.flatMap (rest i)).length = 2*m := by
  induction l with
  | nil => exact ⟨0,rfl⟩
  | cons a l ih =>
    obtain ⟨m,hm⟩ := ih
    rw [List.flatMap_cons,List.length_append,hm]
    have h : (rest i a).length = 0 ∨ (rest i a).length = 2 := by
      unfold rest
      split
      · exact Or.inr rfl
      split
      · exact Or.inr rfl
      split
      · exact Or.inr rfl
      · exact Or.inl rfl
    rcases h with h|h
    · exact ⟨m,by omega⟩
    · exact ⟨m+1,by omega⟩
theorem necessary (t : Tree 12)
    (good : ∀ f g : X → X, read f t = read g t → Agree f g) : 24 ≤ t.depth := by
  have count (i : X) : 12 ≤ ((path t).flatMap (rest i)).length := by
    let l := i :: ((path t).flatMap (rest i))
    have mem (j : X) : j ∈ l := by
      by_cases eq : i = j
      · exact List.mem_cons.mpr (Or.inl eq.symm)
      apply List.mem_cons.mpr
      right
      apply Classical.byContradiction
      intro miss
      have step := good _ _ (unchanged i j eq t miss) i j
      exact eq (step.mp (by simp [merge,Ne.symm eq]))
    have c := Auto.bound (fun j => Classical.choose (List.get_of_mem (mem j))) (by
      intro x y h
      exact (Classical.choose_spec (List.get_of_mem (mem x))).symm.trans
        ((congrArg l.get h).trans (Classical.choose_spec (List.get_of_mem (mem y)))))
    change 12 ≤ ((path t).flatMap (rest i)).length + 1 at c
    obtain ⟨m,hm⟩ := evenCount i (path t)
    omega
  have cap := bound (path t)
  have h := lim t
  unfold total at cap
  have h0 := count 0
  have h1 := count 1
  have h2 := count 2
  have h3 := count 3
  have h4 := count 4
  have h5 := count 5
  have h6 := count 6
  have h7 := count 7
  have h8 := count 8
  have h9 := count 9
  have h10 := count 10
  have h11 := count 11
  omega
theorem gap :
    (∃ bits : Locality.RowN 12 → Fin (2^23), ∀ f g, bits f = bits g → Agree f g) ∧
    ∀ t : Tree 12, (∀ f g : X → X, read f t = read g t → Agree f g) → 24 ≤ t.depth :=
  ⟨Boundary.compact 23 (by decide +kernel),necessary⟩
#print axioms gap
end Twelve
