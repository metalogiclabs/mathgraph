import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Data.Real.Basic

-- Exact comparison for a correction d to a scalar prediction p.
theorem improves (p d y : ℝ) :
    (p+d-y)^2 < (p-y)^2 ↔ d*(2*(y-p)-d) > 0 := by
  constructor <;> intro h <;> nlinarith only [h]

-- No constant can satisfy both 20 percent run bounds when the
-- normalized run means are separated by a factor greater than 1.5.
-- Triangle inequality makes the aggregate bound necessary for WAPE.
theorem incompatible (a b c : ℝ) (sep : 3*a < 2*b)
    (ha : 5*(c-a) ≤ a) (hb : 5*(b-c) ≤ b) : False := by
  linarith

-- Disk convention to diameter/revolutions convention.
theorem conversion (rho c pi n D : ℝ) :
    c*rho*pi*(D/2)^2*(2*pi*n*(D/2))^2 =
    (c*pi^3/4)*rho*n^2*D^4 := by ring
#print axioms improves
#print axioms incompatible
#print axioms conversion

theorem run_witness (a b c : ℝ) (lo : a ≤ 0.002181) (hi : 0.013005 ≤ b)
    (ha : 5*(c-a) ≤ a) (hb : 5*(b-c) ≤ b) : False :=
  incompatible a b c (by linarith) ha hb
#print axioms run_witness
