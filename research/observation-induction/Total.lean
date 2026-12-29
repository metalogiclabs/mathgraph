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
-- Two independent bits, target their XOR. Both answers to reading one
-- coordinate give the same residual cost state: which bits are known.
abbrev Pair := Bool × Bool
def size (p : Pair) : Nat := p.1.toNat + p.2.toNat
def successor (s : Pair) (q : Bool) : Pair :=
  if q then (true,s.2) else (s.1,true)
def enabled (m s : Pair) (q : Bool) : Bool :=
  if q then m.1 && !s.1 else m.2 && !s.2
def xorGame : Game Pair Pair Bool where
  ready m := 3 * size m
  finish s := if s = (true,true) then 0 else 6
  legal m s q := enabled m s q = true
  price _ := 1
  next s q t := t = successor s q
def value (m s : Pair) : Nat :=
  if (s.1 || m.1) && (s.2 || m.2) then 2 - size s else 6
theorem checked (m : Pair) : Certificate xorGame m (value m) := by
  constructor
  · intro s
    exact (by
      intro a b
      obtain ⟨i,j⟩ := a
      obtain ⟨k,l⟩ := b
      cases i <;> cases j <;> cases k <;> cases l <;> decide : ∀ a b : Pair, value a b ≤ xorGame.finish b) m s
  · intro s q ok
    refine ⟨successor s q,rfl,?_⟩
    exact (by
      intro a b
      obtain ⟨i,j⟩ := a
      obtain ⟨k,l⟩ := b
      cases i <;> cases j <;> cases k <;> cases l <;> decide : ∀ a b : Pair, ∀ x : Bool, enabled a b x = true →
      value a b ≤ 1 + value a (successor b x)) m s q ok
  · intro s
    have h := (by
      intro a b
      obtain ⟨i,j⟩ := a
      obtain ⟨k,l⟩ := b
      cases i <;> cases j <;> cases k <;> cases l <;> decide : ∀ a b : Pair, xorGame.finish b ≤ value a b ∨
      ∃ x : Bool, enabled a b x = true ∧ 1 + value a (successor b x) ≤ value a b) m s
    rcases h with stop | ⟨x,ok,price⟩
    · exact .inl stop
    · refine .inr ⟨x,value m (successor s x),ok,price,by omega,?_⟩
      intro t edge
      change t = successor s x at edge
      exact Nat.le_of_eq (congrArg (value m) edge)

theorem xorCurve (u : Nat) (m : Pair) (b : Nat)
    (h : Can xorGame m (false,false) b) :
    min (6*u) (6+2*u) ≤ bill xorGame m u b := by
  have lb := (exactBudget xorGame m _ (checked m) _ _).mp h
  apply Nat.le_trans _ (show bill xorGame m u (value m (false,false)) ≤ bill xorGame m u b from
    Nat.add_le_add_left (Nat.mul_le_mul_left u lb) _)
  obtain ⟨a,c⟩ := m
  cases a <;> cases c <;>
    simp [bill,xorGame,value,size,Nat.mul_comm u] <;> omega
#print axioms checked
#print axioms xorCurve
theorem endpoints :
    Can xorGame (false,false) (false,false) 6 ∧
    Can xorGame (true,true) (false,false) 2 :=
  ⟨(exactBudget xorGame _ _ (checked _) _ _).mpr (by decide),
   (exactBudget xorGame _ _ (checked _) _ _).mpr (by decide)⟩
#print axioms endpoints
end Total
