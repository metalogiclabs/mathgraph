import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith

-- Two runs share RPM slot support [1,2] but need different load cells.
theorem insufficient (f : List Nat → List Nat)
    (a : f [1,2] = [1,2]) (b : f [1,2] = [1,3]) : False := by
  have h : ([1,2] : List Nat) = [1,3] := a.symm.trans b
  cases h

-- With front-pair flag, the two cases are distinguished.
def pair (front : Bool) : List Nat := if front then [1,2] else [1,3]
theorem sufficient : pair true = [1,2] ∧ pair false = [1,3] := by decide

-- Input loads are magnitudes. Exact target change under tandem mapping.
theorem tandem (a b c : ℝ) : (a+c)-(a+b)=c-b := by ring

-- Common-coefficient prediction is invariant to pair speed assignment.
theorem invariant_pair (k x y : ℝ) :
    k*(x^2+y^2) = k*(y^2+x^2) := by ring

-- RMS proxy is exact under replication, otherwise a bounded proxy only.
theorem replicated (k x : ℝ) :
    k*((x^2+x^2+x^2+x^2)/4)=k*x^2 := by ring
theorem proxy_bound (l h a b c d : ℝ)
    (ha : l ≤ a ∧ a ≤ h) (hb : l ≤ b ∧ b ≤ h)
    (hc : l ≤ c ∧ c ≤ h) (hd : l ≤ d ∧ d ≤ h) :
    l ≤ (a+b+c+d)/4 ∧ (a+b+c+d)/4 ≤ h := by
  constructor <;> linarith
#print axioms insufficient
#print axioms sufficient
#print axioms tandem
#print axioms invariant_pair
#print axioms replicated
#print axioms proxy_bound
