import Std
-- LSB is the coefficient of degree four. Adding p before the
-- subtraction makes Nat subtraction exact and leaves residues unchanged.
def observe (p a b c d e w x : Nat) : Nat :=
  let coeff := fun (v i : Nat) => v + 2 * (w / (2^i) % 2) - 1
  ((((coeff a 0 * x + coeff b 1) * x + coeff c 2) * x +
       coeff d 3) * x + coeff e 4) % p % 2

-- Second panel, zero-based case 2. Offsets [-1,0,-4,1,2].
def f := observe 41 40 41 37 42 43
def agrees (w : Nat) : Prop := f w 2 = f 0 2 ∧ f w 3 = f 0 3
theorem works : ∀ w : Fin 32, agrees w.val → f w.val 37 = f w.val 34 := by
  unfold agrees f
  decide +kernel
theorem required :
    agrees 8 ∧ agrees 24 ∧ f 8 34 ≠ f 24 34 ∧
    ∀ x : Fin 32, 2 ≤ x.val → f 8 x.val = f 24 x.val := by
  unfold agrees f
  decide +kernel
-- 37 is encoded by 1 followed by 00101. Every positive word of
-- length <=4 gives x in 2..31. The pair also blocks adaptive trees.

-- First panel cases 56 and 64. Check the ENTIRE residue space.
def g := observe 43 44 46 42 43 46
def h := observe 37 35 35 39 40 35
theorem onlyTarget43 : ∀ x : Fin 43, (g 1 x.val ≠ g 17 x.val ↔ x.val = 35) := by
  unfold g
  decide +kernel
theorem onlyTarget37 : ∀ x : Fin 37, (h 13 x.val ≠ h 29 x.val ↔ x.val = 35) := by
  unfold h
  decide +kernel
#print axioms works
#print axioms required
#print axioms onlyTarget43
#print axioms onlyTarget37
