import Std
namespace Vocab

def adequate (rows : List Nat) (mask : Nat) : Prop :=
  ∀ a ∈ rows, ∀ b ∈ rows, a &&& mask = b &&& mask → a = b

def check (rows : List Nat) (m : Nat) : Bool :=
  rows.all fun a => rows.all fun b => decide (a &&& m ≠ b &&& m ∨ a = b)

theorem exact (rs : List Nat) (m : Nat) : check rs m = true ↔ adequate rs m := by
  simp [check, adequate, List.all_eq_true]
  constructor
  · intro h a ha b hb e
    exact (h a ha b hb).resolve_left (fun n => n e)
  · intro h a ha b hb
    by_cases e : a &&& m = b &&& m
    · exact Or.inr (h a ha b hb e)
    · exact Or.inl e

theorem universal (rs : List Nat) (m : Nat) :
    adequate rs m ↔ ∀ f : Nat → Bool, ∃ g : Nat → Bool, ∀ a ∈ rs, g (a &&& m) = f a := by
  classical
  constructor
  · intro h f
    refine ⟨fun x => decide (∃ a ∈ rs, a &&& m = x ∧ f a = true), ?_⟩
    intro a ha
    apply Bool.eq_iff_iff.mpr
    simp only [decide_eq_true_eq]
    constructor
    · rintro ⟨b,hb,e,t⟩
      rwa [← h b hb a ha e]
    · exact fun t => ⟨a,ha,rfl,t⟩
  · intro h a ha b hb e
    obtain ⟨g,hg⟩ := h (fun x => decide (a = x))
    have t := hg a ha
    rw [e,hg b hb] at t
    simpa using t
#print axioms exact
#print axioms universal
end Vocab
