import Std
namespace Evidence

inductive Action where
  | matchId | discard | create
  deriving DecidableEq, Repr

-- a and b use the same positive unit. NIS = a / b with b > 0.
def gate (a b : Nat) : Action :=
  if a < 4*b then .matchId else if 25*b < a then .create else .discard

-- Sharp certificate for every possible variance in a closed interval.
theorem endpoints (a lo hi : Nat) (h : lo ≤ hi) :
    gate a lo = gate a hi ↔
    ∀ b, lo ≤ b → b ≤ hi → gate a lo = gate a b := by
  constructor
  · intro he b hb hc
    by_cases m : a < 4*lo
    · simp [gate, m, show a < 4*b by omega]
    by_cases n : 25*hi < a
    · simp [gate, m, show ¬ a < 4*b by omega, show 25*b < a by omega,
        show 25*lo < a by omega]
    have t : ¬ a < 4*hi := by
      intro ht
      simp [gate, m, ht] at he
      split at he <;> contradiction
    have u : ¬ 25*lo < a := by
      intro hu
      simp [gate, m, t, n, hu] at he
    simp [gate, m, u, show ¬ a < 4*b by omega, show ¬ 25*b < a by omega]
  · intro hall
    exact hall hi h (Nat.le_refl hi)

-- A log encoding suffices exactly if no retained class straddles decisions.
def sufficient {X E D : Type} (log : X → E) (decision : X → D) :=
  ∀ x y, log x = log y → decision x = decision y

theorem three_distinct {E : Type} (log : Nat → E)
    (h : sufficient log (gate 4225)) :
    log 1300 ≠ log 500 ∧ log 1300 ≠ log 120 ∧ log 500 ≠ log 120 := by
  refine ⟨fun e => ?_, fun e => ?_, fun e => ?_⟩
  · exact (by decide : gate 4225 1300 ≠ gate 4225 500) (h _ _ e)
  · exact (by decide : gate 4225 1300 ≠ gate 4225 120) (h _ _ e)
  · exact (by decide : gate 4225 500 ≠ gate 4225 120) (h _ _ e)

theorem three_suffice (a : Nat) : sufficient (gate a) (gate a) :=
  fun _ _ h => h

-- One fixed residual needs only a class. For arbitrary future squared
-- residuals (rational units), any two distinct variances can be separated.
theorem all_queries (b c : Nat) :
    (∀ a, gate a b = gate a c) ↔ b = c := by
  constructor
  · intro h
    have hb := h (4*b)
    have hc := h (4*c)
    unfold gate at hb hc
    by_cases hbc : b < c
    · simp [show ¬ 4*b < 4*b by omega, show 4*b < 4*c by omega,
        show ¬ 25*b < 4*b by omega] at hb
    by_cases hcb : c < b
    · simp [show ¬ 4*c < 4*c by omega, show 4*c < 4*b by omega,
        show ¬ 25*c < 4*c by omega] at hc
    omega
  · rintro rfl a
    rfl

#print axioms endpoints
#print axioms three_distinct
#print axioms three_suffice
#print axioms all_queries
end Evidence
