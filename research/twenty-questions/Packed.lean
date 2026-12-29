import Optimal
open Inquiry
namespace Packed
def digit (z : ByteArray) (i : Nat) :=
  if h : i < z.size then (z.get i h).toNat - 33 else 0
def word (z : ByteArray) (i : Nat) :=
  digit z i + 90 * (digit z (i+1) + 90 * (digit z (i+2) + 90 * digit z (i+3)))
def coord {n : Nat} (h : 0 < n) (a : Nat) : Fin n := ⟨a%16%n,Nat.mod_lt _ h⟩
def keys (q : Nat) := (List.range 8).filter (fun i => (q / 4096).testBit i)
variable {n : Nat}
def tree (h : 0 < n) (z : ByteArray) : Nat → Nat → Tree n
 | 0, i => .leaf (word z i)
 | d+1,i =>
   let a := word z i
   let b := a-1000000
   if a < 1000000 then .leaf a else
     .ask (coord h b) (coord h (b/16)) (coord h (b/256)) (keys b)
      (tree h z d (i+8)) (tree h z d (i+word z (i+4)))
theorem height (h : 0 < n) (z : ByteArray) (d i : Nat) : (tree h z d i).depth ≤ d := by
  induction d generalizing i with
  | zero => exact Nat.le_refl _
  | succ d ih =>
    simp only [tree]
    split
    · exact Nat.zero_le _
    · simp only [Tree.depth]; exact Nat.succ_le_succ (Nat.max_le.mpr ⟨ih _,ih _⟩)
def walk (h : 0 < n) (z : ByteArray) (w : Fin n → Nat) : Nat → Nat → Nat
 | 0,i => word z i
 | d+1,i =>
   let a := word z i
   let b := a-1000000
   if a < 1000000 then a else
     if (keys b).contains (key (w (coord h b)) (w (coord h (b/16))) (w (coord h (b/256))))
     then walk h z w d (i+8) else walk h z w d (i+word z (i+4))
theorem matchesTree (h : 0 < n) (z : ByteArray) (w : Fin n → Nat) (d i : Nat) :
    walk h z w d i = Inquiry.read w (tree h z d i) := by
  induction d generalizing i with
  | zero => rfl
  | succ d ih =>
    simp only [tree,walk]
    split <;> simp only [Inquiry.read,ih]
def check (h : 0 < n) (z : ByteArray) (d m : Nat) : Bool :=
  ((worlds n).map (fun r => walk h z r.2 d 0)) == List.range m
theorem verified (h : 0 < n) (z : ByteArray) (d m : Nat) (ok : check h z d m = true) :
    (worlds n).length = m ∧ results (tree h z d 0) = List.range (worlds n).length := by
  unfold check at ok
  have eq := eq_of_beq ok
  simp only [matchesTree] at eq
  have c := congrArg List.length eq
  simp only [List.length_map,List.length_range] at c
  exact ⟨c,by rw [c];exact eq⟩
#print axioms verified
end Packed
