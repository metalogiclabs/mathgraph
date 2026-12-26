import Std

namespace ConsequenceFrontier

variable {W E F A : Type}

/-- A policy's loss bound quantifies over every admissible world, not a sample. -/
def Bounded (observe : W → E) (loss : W → A → Nat)
    (budget : Nat) (policy : E → A) : Prop :=
  ∀ w, loss w (policy (observe w)) ≤ budget

theorem refinement_preserves (coarse : W → E) (fine : W → F)
    (forget : F → E) (loss : W → A → Nat) (budget : Nat)
    (project : ∀ w, forget (fine w) = coarse w)
    (policy : E → A) (h : Bounded coarse loss budget policy) :
    Bounded fine loss budget (fun f => policy (forget f)) := by
  intro w
  change loss w (policy (forget (fine w))) ≤ budget
  rw [project w]
  exact h w

/-- Exact feasibility separates by observation fibers, even for infinite W. -/
theorem feasible_iff_fibers (observe : W → E) (loss : W → A → Nat)
    (budget : Nat) :
    (∃ policy : E → A, Bounded observe loss budget policy) ↔
    (∀ e : E, ∃ a : A, ∀ w, observe w = e → loss w a ≤ budget) := by
  constructor
  · intro ⟨policy, h⟩ e
    refine ⟨policy e, ?_⟩
    intro w hw
    rw [← hw]
    exact h w
  · intro h
    classical
    refine ⟨fun e => Classical.choose (h e), ?_⟩
    intro w
    exact Classical.choose_spec (h (observe w)) w rfl

/-- A collision with disjoint acceptable actions refutes every decoder. -/
theorem collision_lower_bound (observe : W → E) (loss : W → A → Nat)
    (budget : Nat) (x y : W) (same : observe x = observe y)
    (block : ∀ a, budget < loss x a ∨ budget < loss y a) :
    ¬ ∃ policy : E → A, Bounded observe loss budget policy := by
  intro ⟨policy, h⟩
  have hy := h y
  rw [← same] at hy
  rcases block (policy (observe x)) with hx | hy'
  · exact (Nat.not_lt_of_ge (h x)) hx
  · exact (Nat.not_lt_of_ge hy) hy'

/-- Expanding the model can invalidate an old bound; restriction cannot. -/
theorem model_restriction (observe : W → E) (loss : W → A → Nat)
    (budget : Nat) (policy : E → A) (admitted : W → Prop)
    (h : Bounded observe loss budget policy) :
    ∀ w, admitted w → loss w (policy (observe w)) ≤ budget := by
  intro w _
  exact h w

/-- Any single world falsifying the budget rules out a uniform guarantee. -/
theorem counterexample_refutes (observe : W → E) (loss : W → A → Nat)
    (budget : Nat) (policy : E → A) (w : W)
    (bad : budget < loss w (policy (observe w))) :
    ¬ Bounded observe loss budget policy := by
  intro h
  exact (Nat.not_lt_of_ge (h w)) bad

#print axioms refinement_preserves
#print axioms feasible_iff_fibers
#print axioms collision_lower_bound
#print axioms model_restriction
#print axioms counterexample_refutes

end ConsequenceFrontier

namespace ConsequenceFrontier

/-- The expanded numerical model has these three action menus in one fiber.
    Pairwise agreement does not give a common loss-bounded action. -/
inductive Exposure where
  | ordinary | criticalPositive | criticalNegative
  deriving DecidableEq

inductive Decision where
  | negative | positive | defer
  deriving DecidableEq

def loss3 : Exposure → Decision → Nat
  | .ordinary, .negative => 0
  | .ordinary, .positive => 1
  | .ordinary, .defer => 10
  | .criticalPositive, .negative => 100
  | .criticalPositive, .positive => 0
  | .criticalPositive, .defer => 5
  | .criticalNegative, .negative => 0
  | .criticalNegative, .positive => 100
  | .criticalNegative, .defer => 5

theorem every_pair_feasible (x y : Exposure) :
    ∃ a : Decision, loss3 x a ≤ 5 ∧ loss3 y a ≤ 5 := by
  cases x <;> cases y <;>
    first
    | exact ⟨.negative, by decide, by decide⟩
    | exact ⟨.positive, by decide, by decide⟩
    | exact ⟨.defer, by decide, by decide⟩

theorem triple_infeasible :
    ¬ ∃ policy : Unit → Decision, Bounded (fun _ : Exposure => ()) loss3 5 policy := by
  intro ⟨policy, h⟩
  cases hp : policy () with
  | negative =>
    have h' := h .criticalPositive
    change loss3 .criticalPositive (policy ()) ≤ 5 at h'
    simp [hp, loss3] at h'
  | positive =>
    have h' := h .criticalNegative
    change loss3 .criticalNegative (policy ()) ≤ 5 at h'
    simp [hp, loss3] at h'
  | defer =>
    have h' := h .ordinary
    change loss3 .ordinary (policy ()) ≤ 5 at h'
    simp [hp, loss3] at h'

def criticalBit : Exposure → Bool
  | .ordinary => false
  | _ => true

def truthBit : Exposure → Bool
  | .criticalPositive => true
  | _ => false

/-- One trusted criticality bit restores the loss bound despite the collision. -/
theorem criticality_bit_suffices :
    Bounded criticalBit loss3 5 (fun b => if b then .defer else .negative) := by
  intro w
  cases w <;> decide

/-- Alternatively, one independently certified decision bit restores zero loss. -/
theorem decision_bit_suffices :
    Bounded truthBit loss3 0 (fun b => if b then .positive else .negative) := by
  intro w
  cases w <;> decide

#print axioms every_pair_feasible
#print axioms triple_infeasible
#print axioms criticality_bit_suffices
#print axioms decision_bit_suffices

end ConsequenceFrontier
