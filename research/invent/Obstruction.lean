import Std
namespace Witness
abbrev P := Int × Int
def move (p : P) : P := (p.1 + 2,p.2 + 1)
def turn (p : P) : P := (-p.2,p.1)
def power (f : P → P) : Nat → P → P
  | 0,p => p
  | n+1,p => f (power f n p)

def axes (p : P) := p.1 = 2*p.2 ∨ p.2 = -2*p.1
theorem moves (n : Nat) : (power move n (0,0)).1 = 2*(power move n (0,0)).2 := by
  induction n with
  | zero => decide
  | succ n ih => simp only [power,move]; omega

theorem turns (n : Nat) (p : P) (h : axes p) : axes (power turn n p) := by
  induction n with
  | zero => exact h
  | succ n ih =>
    unfold axes at *
    simp only [power,turn]
    omega

theorem oldImpossible (m n : Nat) :
    let w := move (turn (move (0,0)))
    w ≠ power move m (power turn n (0,0)) ∧
    w ≠ power turn n (power move m (0,0)) := by
  have z : power turn n (0,0) = (0,0) := by
    induction n with
    | zero => rfl
    | succ n ih => rw [power,ih]; rfl
  have bad : ¬ axes (move (turn (move (0,0)))) := by unfold axes; decide
  dsimp only
  rw [z]
  constructor
  · intro e
    exact bad (e.symm ▸ (show axes (power move m (0,0)) from Or.inl (moves m)))
  · intro e
    apply bad
    rw [e]
    exact turns n _ (Or.inl (moves m))
#print axioms oldImpossible
end Witness
