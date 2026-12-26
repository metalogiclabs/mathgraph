import Native
open Native

theorem countLower {C : Type} (cells q : List C) (nd : cells.Nodup)
    (incl : ∀ i ∈ cells, i ∈ q) : cells.length ≤ q.length := by
  classical
  induction cells generalizing q with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨hx,hn⟩ := List.nodup_cons.mp nd
    have mem : x ∈ q := incl x (by simp)
    have sub : ∀ i ∈ xs, i ∈ q.erase x := by
      intro i hi
      have ne : i ≠ x := by
        intro e
        exact hx (e ▸ hi)
      exact (List.mem_erase_of_ne ne).mpr (incl i (by simp [hi]))
    have l := ih (q.erase x) hn sub
    have len := List.length_erase_of_mem mem
    have pos := List.length_pos_of_mem mem
    simp only [List.length_cons]
    omega

def signatures (m : Model) (R W : List Word) :=
  R.map fun x => W.map fun z => m.out ((x ++ z).foldl m.go 0)

theorem lower (p : Image) (m : Model) (r : Link) (ok : check p m r = true)
    (R W : List Word) (nd : (signatures m R W).Nodup)
    {S : Type} (t : S → Bool → S) (s : S) (f : S → Bool)
    (matchesAll : ∀ w : Word, observe p (trace p 0 w) = some (f (w.foldl t s)))
    (states : List S) (cover : ∀ w : Word, w.foldl t s ∈ states) :
    R.length ≤ states.length := by
  let read := fun i => W.map fun z => f (z.foldl t i)
  have incl : ∀ v ∈ signatures m R W, v ∈ states.map read := by
    intro v hv
    obtain ⟨x,hx,rfl⟩ := List.mem_map.mp hv
    refine List.mem_map.mpr ⟨_,cover x,?_⟩
    unfold read
    apply congrArg (fun g : Word → Bool => W.map g)
    funext z
    have e := (matchesAll (x ++ z)).symm.trans (universal p m r ok (x ++ z))
    rw [List.foldl_append] at e
    exact Option.some.inj e
  simpa [signatures] using countLower _ _ nd incl

theorem upper (p : Image) (m : Model) (r : Link) (ok : check p m r = true)
    (n : Nat) (small : r.all (fun entry => decide (entry.2 < n)) = true)
    (w : Word) : w.foldl m.go 0 < n := by
  obtain ⟨s,_,mem,_⟩ := simulate p m r ok w
  exact of_decide_eq_true (List.all_eq_true.mp small (s,w.foldl m.go 0) mem)

#print axioms lower
#print axioms upper
