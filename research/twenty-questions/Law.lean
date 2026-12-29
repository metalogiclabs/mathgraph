import Adaptive
namespace Law
open Inquiry
variable {X : Type} (Q : (X → Bool) → Prop) (R : X → X → Prop)
def same (S : X → Prop) := ∀ x y, S x → S y → R x y
def side (S : X → Prop) (q : X → Bool) (b : Bool) := fun x => S x ∧ q x = b
def fits : Nat → (X → Prop) → Prop
 | 0, S => same R S
 | d+1, S => same R S ∨ ∃ q, Q q ∧ fits d (side S q true) ∧ fits d (side S q false)
def legal : Strategy X → Prop
 | .stop _ => True
 | .ask q a b => Q q ∧ legal a ∧ legal b
def solves (S : X → Prop) (t : Strategy X) :=
 ∀ x y, S x → S y → run x t = run y t → R x y
def attainable (d : Nat) (S : X → Prop) :=
 ∃ t, legal Q t ∧ depth t ≤ d ∧ solves R S t
theorem trivialCase (d : Nat) (S : X → Prop) (h : same R S) : attainable Q R d S :=
 ⟨.stop 0,True.intro,Nat.zero_le _,fun x y a b _ => h x y a b⟩
-- Relabel leaves so outputs from opposite sides never collide.
def tag (i : Nat) : Strategy X → Strategy X
 | .stop j => .stop (2*j+i)
 | .ask q a b => .ask q (tag i a) (tag i b)
theorem tags (i : Nat) (t : Strategy X) :
 legal Q (tag i t) = legal Q t ∧ depth (tag i t) = depth t ∧
 ∀ x, run x (tag i t) = 2*run x t+i := by
 induction t with
 | stop => simp [tag,run,depth,legal]
 | ask q a b ia ib =>
    simp only [tag,legal,depth,run,ia.1,ia.2.1,ia.2.2,ib.1,ib.2.1,ib.2.2]
    refine ⟨True.intro,True.intro,?_⟩
    intro x
    split <;> rfl
theorem exactDepth (d : Nat) (S : X → Prop) : fits Q R d S ↔ attainable Q R d S := by
 induction d generalizing S with
 | zero =>
    refine ⟨trivialCase Q R 0 S,?_⟩
    rintro ⟨t,_,ht,h⟩
    cases t with
    | stop => exact fun x y a b => h x y a b rfl
    | ask => simp [depth] at ht
 | succ d ih =>
    rw [fits]
    constructor
    · rintro (z|⟨q,hq,a,b⟩)
      · exact trivialCase Q R _ _ z
      obtain ⟨s,ls,ds,hs⟩ := (ih _).mp a
      obtain ⟨t,lt,dt,ht⟩ := (ih _).mp b
      have u := tags Q 0 s
      have v := tags Q 1 t
      refine ⟨.ask q (tag 0 s) (tag 1 t),?_,?_,?_⟩
      · rw [legal,u.1,v.1];exact ⟨hq,ls,lt⟩
      · rw [depth,u.2.1,v.2.1];exact Nat.succ_le_succ (Nat.max_le.mpr ⟨ds,dt⟩)
      · intro x y hx hy e
        cases ex : q x <;> cases ey : q y <;> simp [run,ex,ey,u.2.2,v.2.2] at e
        · exact ht x y ⟨hx,ex⟩ ⟨hy,ey⟩ (by omega)
        · omega
        · omega
        · exact hs x y ⟨hx,ex⟩ ⟨hy,ey⟩ (by omega)
    · rintro ⟨t,l,h,o⟩
      cases t with
      | stop => exact Or.inl (fun x y a b => o x y a b rfl)
      | ask q s t =>
         rw [legal] at l
         rw [depth] at h
         have a := Nat.max_le.mp (Nat.le_of_succ_le_succ h)
         refine Or.inr ⟨q,l.1,(ih _).mpr ⟨s,l.2.1,a.1,?_⟩,(ih _).mpr ⟨t,l.2.2,a.2,?_⟩⟩
         all_goals
           rintro x y ⟨hx,ex⟩ ⟨hy,ey⟩ e
           exact o x y hx hy (by simp [run,ex,ey,e])
theorem capacity {S : X → Prop} {d m : Nat} (h : fits Q R d S)
 (f : Fin m → X) (valid : ∀ i, S (f i)) (diff : ∀ i j, R (f i) (f j) → i = j) :
 m ≤ 2^d := by
 obtain ⟨t,_,a,b⟩ := (exactDepth Q R d S).mp h
 obtain ⟨u,e⟩ := encode t d a
 exact Auto.bound (fun i => u (f i)) (fun i j eq => diff i j (b _ _ (valid i) (valid j) (e _ _ eq)))
#print axioms exactDepth
#print axioms capacity
end Law
