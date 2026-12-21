import Boundary
open Boundary
namespace Lasso
def Periodic (m p : Nat) (f : Nat → Bool) : Prop :=
  ∀ k, m ≤ k → f (k+p) = f k

theorem repeatAdd {m p : Nat} {f : Nat → Bool} (h : Periodic m p f)
    (k : Nat) (hk : m ≤ k) (t : Nat) : f (k+p*t) = f k := by
  induction t with
  | zero => simp
  | succ t ih =>
    rw [Nat.mul_succ, ← Nat.add_assoc, h _ (by omega), ih]

-- Every structural weakening is characterized, independently of the observed labels.
theorem inclusion (a p b q : Nat) (hp : 0 < p) (hq : 0 < q) :
    (∀ f, Periodic a p f → Periodic b q f) ↔ a ≤ b ∧ p ∣ q := by
  constructor
  · intro inc
    constructor
    · apply Decidable.byContradiction
      intro no
      have h : Periodic a p (fun i => decide (i = b)) := by
        intro i hi
        simp [show i+p ≠ b by omega,show i ≠ b by omega]
      have bad := inc _ h b (by omega)
      simp at bad
      omega
    · let f := fun i : Nat => decide (i % p = b % p)
      have h : Periodic a p f := by
        intro i hi
        simp [f, Nat.add_mod_right]
      have test := inc _ h b (by omega)
      have rem : (b+q) % p = b % p := by simpa [f] using test
      have h1 := Nat.mod_add_div (b+q) p
      have h2 := Nat.mod_add_div b p
      rw [rem] at h1
      refine ⟨(b+q)/p - b/p, ?_⟩
      rw [Nat.mul_sub]
      omega
  · rintro ⟨hle,t,rfl⟩ f hf k hk
    exact repeatAdd hf k (by omega) t

-- Laws may be infinite in number. Each allowed law admits all of its labelings.
def Family (laws : Nat → Nat → Prop) : H Nat :=
  fun f => ∃ m p, laws m p ∧ 0 < p ∧ Periodic m p f
def Bounded (laws : Nat → Nat → Prop) :=
  ∃ B, ∀ m p, laws m p → 0 < p → m+p ≤ B

theorem horizon (laws : Nat → Nat → Prop) (B : Nat)
    (h : ∀ m p, laws m p → 0 < p → m+p ≤ B) :
    Separates (Family laws) (List.range (B+B*B)) := by
  rintro f g ⟨a,p,hp,posp,fper⟩ ⟨b,q,hq,posq,gper⟩ agree
  have ha := h a p hp posp
  have hb := h b q hq posq
  have hm := Nat.mul_le_mul (show p ≤ B by omega) (show q ≤ B by omega)
  have positive := Nat.mul_pos posp posq
  funext n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases early : n < B+B*B
    · exact agree n (List.mem_range.mpr early)
    · let k := n-p*q
      have e : k+p*q = n := by omega
      have u := repeatAdd fper k (by omega) q
      have v := repeatAdd gper k (by omega) p
      rw [Nat.mul_comm q p] at v
      rw [e] at u v
      exact u.trans ((ih k (by omega)).trans v.symm)

theorem exactBoundary (laws : Nat → Nat → Prop) :
    Learns (Family laws) ↔ Bounded laws := by
  constructor
  · intro h
    obtain ⟨xs,sep⟩ := sufficesFinite _ (necessary _ h)
    let k := xs.sum+1
    refine ⟨k, ?_⟩
    intro m p law hp
    apply Decidable.byContradiction
    intro bad
    have small (x : Nat) (hx : x ∈ xs) : x < k := by
      have aux (ys : List Nat) (hy : x ∈ ys) : x ≤ ys.sum := by
        induction ys with
        | nil => contradiction
        | cons a l ih =>
          rw [List.sum_cons]
          rcases List.mem_cons.mp hy with rfl | ht
          · omega
          · have := ih ht
            omega
      have := aux xs hx
      unfold k
      omega
    let idx := fun x => if x < m then x else m + (x-m)%p
    have early (x : Nat) (hx : x < m+p) : idx x = x := by
      unfold idx
      split
      · rfl
      · rw [Nat.mod_eq_of_lt (by omega)]
        omega
    let g := fun i => decide (idx i = k)
    have per : Periodic m p g := by
      intro i hi
      simp [g, idx, show ¬ i < m by omega, show ¬ i+p < m by omega,
            show i+p-m = i-m+p by omega]
    have e := sep (fun _ => false) g ⟨m,p,law,hp,fun _ _ => rfl⟩ ⟨m,p,law,hp,per⟩
      (by
        intro x hx
        have := small x hx
        simp [g, early x (by omega), show x ≠ k by omega])
    have wrong := congrFun e k
    simp [g, early k (by omega)] at wrong
  · rintro ⟨B,h⟩
    exact fromFixed _ _ (horizon laws B h)
#print axioms inclusion
#print axioms horizon
#print axioms exactBoundary
end Lasso
