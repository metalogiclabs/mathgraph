import Optimal
namespace Inquiry
-- Yes/no trees are allowed arbitrary tests, even nonlocal ones.
inductive Strategy (X : Type) where
 | stop (label : Nat)
 | ask (q : X → Bool) (a b : Strategy X)
variable {X : Type}
def depth : Strategy X → Nat
 | .stop _ => 0
 | .ask _ a b => max (depth a) (depth b) + 1
def run (x : X) : Strategy X → Nat
 | .stop i => i
 | .ask q a b => if q x then run x a else run x b
theorem encode (s : Strategy X) (d : Nat) (h : depth s ≤ d) :
    ∃ bits : X → Fin (2^d), ∀ x y, bits x = bits y → run x s = run y s := by
  induction s generalizing d with
  | stop => exact ⟨fun _ => ⟨0,Nat.pow_pos (by decide)⟩,fun _ _ _ => rfl⟩
  | ask q a b ha hb =>
    unfold depth at h
    cases d with
    | zero => omega
    | succ d =>
      obtain ⟨u,hu⟩ := ha d (by omega)
      obtain ⟨v,hv⟩ := hb d (by omega)
      let w (x : X) : Fin (2^(d+1)) :=
        if q x then ⟨(u x).val,by rw [Nat.pow_succ];omega⟩
        else ⟨2^d+(v x).val,by rw [Nat.pow_succ];omega⟩
      refine ⟨w,?_⟩
      intro x y e
      have m := congrArg Fin.val e
      cases i : q x <;> cases j : q y <;> simp only [run,w,i,j,if_true,if_false,Bool.false_eq_true] at m ⊢
      · exact hv _ _ (Fin.ext (by omega))
      · omega
      · omega
      · exact hu _ _ (Fin.ext m)
theorem adaptive {n : Nat} (t : Tree n) (checked : results t = List.range (worlds n).length)
    (s : Strategy (Fin n → Nat)) (ok : ∀ f g, run f s = run g s → Agree f g) :
    (worlds n).length ≤ 2^(depth s) := by
  obtain ⟨u,h⟩ := encode s (depth s) (Nat.le_refl _)
  exact lower t checked _ u (fun f g eq => ok f g (h f g eq))
#print axioms adaptive
end Inquiry
