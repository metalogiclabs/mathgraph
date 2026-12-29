import Std
namespace V4
-- Costs in hundredths of a nanosecond. A fixed three-action decision problem.
def choose (a b c : Nat) : Nat :=
  if a ≤ b ∧ a ≤ c then 0 else if b ≤ c then 1 else 2

def bill (i a b c : Nat) : Nat :=
  if i = 0 then a else if i = 1 then b else c

theorem optimal (a b c : Nat) :
    choose a b c ≤ 2 ∧ ∀ i : Nat, bill (choose a b c) a b c ≤ bill i a b c := by
  unfold choose
  split
  · constructor
    · decide
    · intro i
      simp [bill]
      split_ifs <;> omega
  · split
    · constructor
      · decide
      · intro i
        simp [bill]
        split_ifs <;> omega
    · constructor
      · decide
      · intro i
        simp [bill]
        split_ifs <;> omega

def budget (work fee : Nat) := choose (100*work) (94*work+100*fee) (91*work+200*fee)

theorem budget_optimal (work fee : Nat) :
    ∀ i, bill (budget work fee) (100*work) (94*work+100*fee) (91*work+200*fee)
      ≤ bill i (100*work) (94*work+100*fee) (91*work+200*fee) :=
  (optimal _ _ _).2

theorem stop (work fee : Nat) : budget work fee = 0 ↔ 6*work ≤ 100*fee := by
  unfold budget choose
  split_ifs <;> omega

-- Missing options cost strictly more than the available direct action.
def pick (k a b c : Nat) := choose (100*a)
  (if 1 ≤ k then 103*b else 100*a+1)
  (if 2 ≤ k then 103*c else 100*a+1)

theorem feasible (k a b c : Nat) : pick k a b c ≤ k := by
  unfold pick choose
  split_ifs <;> omega

theorem pick_optimal (k a b c i : Nat) (hi : i ≤ k) (hj : i ≤ 2) :
    bill (pick k a b c) (100*a) (103*b) (103*c) ≤ bill i (100*a) (103*b) (103*c) := by
  unfold pick choose bill
  split_ifs <;> omega
end V4
#print axioms V4.budget_optimal
#print axioms V4.pick_optimal
