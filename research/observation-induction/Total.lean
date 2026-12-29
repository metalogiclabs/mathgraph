import Std
namespace Total
-- S is a nonempty candidate set. Q includes a purchased menu's legal
-- questions. next enumerates only realizable answer cells.
structure Game (M S Q : Type) where
  ready : M → Nat
  finish : S → Nat
  legal : M → S → Q → Prop
  price : Q → Nat
  next : S → Q → S → Prop

variable {M S Q : Type} (g : Game M S Q)
inductive Can (m : M) : S → Nat → Prop where
  | stop (s : S) (b : Nat) : g.finish s ≤ b → Can m s b
  | ask (s : S) (q : Q) (b r : Nat) :
      g.legal m s q → g.price q + r ≤ b →
      (∀ t, g.next s q t → Can m t r) → Can m s b

structure Certificate (m : M) (v : S → Nat) : Prop where
  stop : ∀ s, v s ≤ g.finish s
  lower : ∀ s q, g.legal m s q →
    ∃ t, g.next s q t ∧ v s ≤ g.price q + v t
  attain : ∀ s, g.finish s ≤ v s ∨
    ∃ q r, g.legal m s q ∧ g.price q + r ≤ v s ∧ r < v s ∧
      ∀ t, g.next s q t → v t ≤ r

theorem exactBudget (m : M) (v : S → Nat) (h : Certificate g m v)
    (s : S) (b : Nat) : Can g m s b ↔ v s ≤ b := by
  constructor
  · intro plan
    induction plan with
    | stop s b done => exact Nat.le_trans (h.stop s) done
    | ask s q b r legal cost _ ih =>
      obtain ⟨t,edge,lo⟩ := h.lower s q legal
      have := ih t edge
      omega
  · induction b using Nat.strongRecOn generalizing s with
    | ind b ih =>
      intro hb
      rcases h.attain s with done | ⟨q,r,legal,cost,dec,tail⟩
      · exact .stop s b (Nat.le_trans done hb)
      · exact .ask s q b r legal (Nat.le_trans cost hb)
          (fun t edge => ih r (by omega) t (tail t edge))

def bill (m : M) (uses perRun : Nat) := g.ready m + uses * perRun

theorem optimal (v : M → S → Nat) (cert : ∀ m, Certificate g m (v m))
    (s : S) (uses : Nat) (best : M)
    (chosen : ∀ m, bill g best uses (v best s) ≤ bill g m uses (v m s)) :
    Can g best s (v best s) ∧
    ∀ m b, Can g m s b → bill g best uses (v best s) ≤ bill g m uses b := by
  constructor
  · exact (exactBudget g best _ (cert best) s _).mpr (Nat.le_refl _)
  · intro m b plan
    have lb := (exactBudget g m _ (cert m) s b).mp plan
    exact Nat.le_trans (chosen m) (Nat.add_le_add_left (Nat.mul_le_mul_left uses lb) _)

-- The exact break-even inequality for a fixed set versus immediate completion.
theorem pays (setup uses run base : Nat) :
    setup + uses*run < uses*base ↔ setup < uses*(base-run) := by
  rw [Nat.mul_sub]
  omega
#print axioms exactBudget
#print axioms optimal
#print axioms pays
end Total
