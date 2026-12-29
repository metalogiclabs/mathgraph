import Locality
namespace Boundary
open Inquiry Locality
variable {n : Nat}
def ways : Nat → Nat → Nat
 | 0, _ => 1
 | d+1,k => k * ways d k + ways d (k+1)

theorem plus (a b : List Nat) : (a++b).sum = a.sum+b.sum := by
  induction a with
  | nil => simp
  | cons x xs ih => simp [ih,Nat.add_assoc]
def mass (d : Nat) (rows : List (Row n)) := (rows.map fun r => ways d r.1).sum
def next (r : Row n) : List (Row (n+1)) := (List.range (r.1+1)).map (extend r)
theorem one (d : Nat) (r : Row n) : mass d (next r) = ways (d+1) r.1 := by
  unfold mass next
  rw [List.range_succ,List.map_append,List.map_append,plus,List.map_map]
  have a : List.map ((fun t : Row (n+1) => ways d t.1) ∘ extend r) (List.range r.1) =
      List.replicate r.1 (ways d r.1) := by
    have h : List.map ((fun t : Row (n+1) => ways d t.1) ∘ extend r) (List.range r.1) =
        List.map (Function.const Nat (ways d r.1)) (List.range r.1) := by
      apply List.map_congr_left
      intro i hi
      have l := List.mem_range.mp hi
      change ways d (max r.1 (i+1)) = ways d r.1
      rw [Nat.max_eq_left l]
    rw [h,List.map_const,List.length_range]
  rw [a,List.sum_replicate_nat]
  simp [extend,ways]
theorem step (d : Nat) (l : List (Row n)) :
    mass d (l.flatMap next) = mass (d+1) l := by
  induction l with
  | nil => rfl
  | cons a b ih =>
    rw [List.flatMap_cons]
    unfold mass at *
    rw [List.map_append,plus,ih]
    exact congrArg (fun x => x + _) (one d a)
theorem census (n d : Nat) : mass d (worlds n) = ways (d+n) 0 := by
  induction n generalizing d with
  | zero => simp [mass,worlds]
  | succ n ih =>
    change mass d ((worlds n).flatMap next) = _
    rw [step,ih,show d+1+n=d+n.succ by omega]
theorem number (n : Nat) : (worlds n).length = ways n 0 := by
  have a (l : List (Row n)) : mass 0 l = l.length := by
    unfold mass
    induction l with
    | nil => rfl
    | cons a b ih => rw [List.map_cons,List.sum_cons,ih,List.length_cons];simp [ways,Nat.add_comm]
  simpa only [a,Nat.zero_add] using census n 0

theorem compact (d : Nat) (cap : ways n 0 ≤ 2^d) :
    ∃ bits : RowN n → Fin (2^d), ∀ f g, bits f = bits g → Agree f g := by
  have witness (f : RowN n) : ∃ i : Fin (worlds n).length,
      Agree f ((worlds n).get i).2 := by
    obtain ⟨x,hx,_,h⟩ := complete f
    obtain ⟨i,rfl⟩ := List.get_of_mem hx
    exact ⟨i,h⟩
  rw [←number] at cap
  refine ⟨fun f => Fin.castLE cap (Classical.choose (witness f)),?_⟩
  intro f g eq
  have hi : Classical.choose (witness f) = Classical.choose (witness g) :=
    Fin.ext (congrArg (fun i : Fin (2^d) => i.val) eq)
  have a := Classical.choose_spec (witness f)
  rw [hi] at a
  exact fun i j => (a i j).trans ((Classical.choose_spec (witness g)) i j).symm

theorem thirteen :
    (∃ bits : RowN 13 → Fin (2^25), ∀ f g, bits f = bits g → Agree f g) ∧
    ∀ t : Plan 13 3, (∀ f g, eval f t = eval g t → Agree f g) → 26 ≤ height t := by
  refine ⟨compact 25 (by decide +kernel),?_⟩
  intro t h
  have b := needed t h
  change 78 ≤ height t * 3 at b
  omega
#print axioms thirteen
end Boundary
