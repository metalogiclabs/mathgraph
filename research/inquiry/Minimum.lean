import Std
namespace Inquiry
variable {S Q : Type}
structure Game (S Q : Type) where
  stop : S → Prop
  legal : S → Q → Prop
  cost : S → Q → Nat
  positive : ∀ s q, 0 < cost s q
  outcome : S → Q → S → Prop

inductive Can (g : Game S Q) : S → Nat → Prop where
  | done {s b} : g.stop s → Can g s b
  | ask {s q b} : g.legal s q → g.cost s q ≤ b →
      (∀ t, g.outcome s q t → Can g t (b - g.cost s q)) → Can g s b

-- none is unreachable at every finite budget.
def Fits (d : S → Option Nat) (s : S) (b : Nat) :=
  ∃ n, d s = some n ∧ n ≤ b

def Certificate (g : Game S Q) (d : S → Option Nat) :=
  ∀ s b, Fits d s b ↔ g.stop s ∨
    ∃ q, g.legal s q ∧ g.cost s q ≤ b ∧
      ∀ t, g.outcome s q t → Fits d t (b - g.cost s q)

variable {g : Game S Q} {d : S → Option Nat}
theorem exactBudget (cert : Certificate g d) (s : S) (b : Nat) :
    Can g s b ↔ Fits d s b := by
  induction b using Nat.strongRecOn generalizing s with
  | ind b ih =>
    rw [cert s b]
    constructor
    · intro h
      cases h with
      | done hs => exact Or.inl hs
      | @ask _ q _ hq hc next =>
        have hp := g.positive s q
        exact Or.inr ⟨q,hq,hc,fun t ht => (ih _ (show b - g.cost s q < b by omega) t).mp (next t ht)⟩
    · rintro (h | ⟨q,hq,hc,next⟩)
      · exact .done h
      · have hp := g.positive s q
        exact .ask hq hc (fun t ht => (ih _ (show b - g.cost s q < b by omega) t).mpr (next t ht))

theorem minimum (cert : Certificate g d) (s : S) (n : Nat) (h : d s = some n) :
    Can g s n ∧ ∀ b, Can g s b → n ≤ b := by
  constructor
  · exact (exactBudget cert s n).mpr ⟨n,h,Nat.le_refl n⟩
  · intro b hb
    obtain ⟨k,hk,le⟩ := (exactBudget cert s b).mp hb
    have e := Option.some.inj (h.symm.trans hk)
    exact e.symm ▸ le

theorem impossible (cert : Certificate g d) (s : S) (h : d s = none) :
    ∀ b, ¬ Can g s b := by
  intro b hb
  obtain ⟨k,hk,_⟩ := (exactBudget cert s b).mp hb
  simp [h] at hk
#print axioms minimum
#print axioms impossible
end Inquiry
