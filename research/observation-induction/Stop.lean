import Std
namespace Inquiry
-- Costs are summed over equally weighted cases reaching a history.
-- The two children correspond to no improvement / an improvement.
inductive Tree where
  | leaf (now : Nat)
  | step (now fee : Nat) (flat better : Tree)

def now : Tree → Nat
  | .leaf n => n
  | .step n _ _ _ => n
def value : Tree → Nat
  | .leaf n => n
  | .step n c a b => min n (c + value a + value b)

inductive Policy where
  | stop
  | buy (flat better : Policy)
def cost : Tree → Policy → Nat
  | .leaf n, _ => n
  | .step n _ _ _, .stop => n
  | .step _ c a b, .buy x y => c + cost a x + cost b y
def learn : Tree → Policy
  | .leaf _ => .stop
  | .step n c a b => if c + value a + value b < n then
      .buy (learn a) (learn b) else .stop

theorem attainable (t : Tree) : cost t (learn t) = value t := by
  induction t with
  | leaf n => rfl
  | step n c a b ha hb =>
    simp only [learn, value]
    split <;> simp only [cost,ha,hb] <;> omega

theorem optimal (t : Tree) (p : Policy) : value t ≤ cost t p := by
  induction t generalizing p with
  | leaf n => cases p <;> exact Nat.le_refl n
  | step n c a b ha hb =>
    cases p with
    | stop => exact Nat.min_le_left _ _
    | buy x y =>
      have h := ha x
      have k := hb y
      simp only [value,cost]
      omega

-- Maximum integer fee giving a weak improvement. Strict benefit
-- also requires that the free continuation is strictly better.
theorem worth (n c : Nat) (a b : Tree) :
    (∃ x y, cost (.step n c a b) (.buy x y) < n) ↔
    c < n - (value a + value b) := by
  constructor
  · rintro ⟨x,y,h⟩
    have u := optimal a x
    have v := optimal b y
    simp only [cost] at h
    omega
  · intro h
    refine ⟨learn a, learn b, ?_⟩
    simp only [cost,attainable]
    omega

theorem verified (t : Tree) (p : Policy) (h : cost t p = value t) :
    ∀ q, cost t p ≤ cost t q := by
  intro q
  rw [h]
  exact optimal t q
#print axioms attainable
#print axioms optimal
#print axioms worth
#print axioms verified
end Inquiry
