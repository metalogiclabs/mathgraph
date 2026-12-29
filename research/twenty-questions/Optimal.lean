import Partition
namespace Inquiry
variable {n : Nat}
inductive Tree (n : Nat) where
  | leaf (i : Nat)
  | ask (a b c : Fin n) (keys : List Nat) (yes no : Tree n)
def Tree.depth : Tree n → Nat
  | .leaf _ => 0
  | .ask _ _ _ _ y z => max y.depth z.depth + 1
def key {A : Type} [DecidableEq A] (x y z : A) : Nat :=
  (if x = y then 1 else 0) + (if x = z then 2 else 0) + (if y = z then 4 else 0)
def read {A : Type} [DecidableEq A] (f : Fin n → A) : Tree n → Nat
  | .leaf i => i
  | .ask a b c l y z => if l.contains (key (f a) (f b) (f c)) then read f y else read f z
def results (t : Tree n) := (worlds n).map (fun r => read r.2 t)
theorem invariant {A B : Type} [DecidableEq A] [DecidableEq B]
    (f : Fin n → A) (g : Fin n → B) (h : Agree f g) (t : Tree n) :
    read f t = read g t := by
  induction t with
  | leaf => rfl
  | ask a b c l y z ih jh => simp only [read,key,h a b,h a c,h b c,ih,jh]
theorem rank (t : Tree n) (ok : results t = List.range (worlds n).length)
    (i : Fin (worlds n).length) : read ((worlds n).get i).2 t = i.val := by
  have e := congrArg (fun l => l[i.val]?) ok
  simp only [results,List.getElem?_map,List.getElem?_eq_getElem i.isLt,
    List.getElem?_eq_getElem (show i.val < (List.range (worlds n).length).length by simp),
    List.getElem_range,Option.map_some,Option.some.injEq] at e
  exact Option.some.inj e

theorem recover (t : Tree n) (ok : results t = List.range (worlds n).length)
    {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin n → A) (g : Fin n → B) :
    read f t = read g t ↔ Agree f g := by
  refine ⟨?_,fun h => invariant f g h t⟩
  intro eq
  obtain ⟨x,hx,_,fx⟩ := complete f
  obtain ⟨y,hy,_,gy⟩ := complete g
  obtain ⟨i,rfl⟩ := List.get_of_mem hx
  obtain ⟨j,rfl⟩ := List.get_of_mem hy
  have ij : i = j := Fin.ext (by
    rw [invariant f _ fx t,invariant g _ gy t,rank t ok,rank t ok] at eq
    exact eq)
  subst j
  exact fun a b => (fx a b).trans (gy a b).symm

theorem lower (t : Tree n) (ok : results t = List.range (worlds n).length)
    (d : Nat) (bits : (Fin n → Nat) → Fin (2^d))
    (valid : ∀ f g, bits f = bits g → Agree f g) :
    (worlds n).length ≤ 2^d := by
  apply Auto.bound (fun i => bits ((worlds n).get i).2)
  intro i j h
  have z := invariant _ _ (valid _ _ h) t
  rw [rank t ok,rank t ok] at z
  exact Fin.ext z
#print axioms recover
#print axioms lower
end Inquiry
