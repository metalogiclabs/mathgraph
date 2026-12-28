import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

-- Units of 1/10000. A necessary condition for 20% absolute error
-- follows from bounding the absolute value of the sum by the sum of absolutes.
def compatible (s c : ℝ) := 4*s ≤ 80*c ∧ 80*c ≤ 6*s

theorem necessary (sumObs prediction totalAbs : ℝ)
    (a : sumObs-16*prediction ≤ totalAbs)
    (b : 16*prediction-sumObs ≤ totalAbs)
    (h : 5*totalAbs ≤ sumObs) : compatible sumObs prediction := by
  unfold compatible
  constructor <;> linarith

-- A = SF 11x7, B = SF 11x3.8, C = Sport 8x7, D = Sport 8x4.
-- Neither single family, diameter nor pitch can distinguish A from
-- every incompatible series. A lies between D and C in pitch/diameter.
theorem no_single (a b c d : ℝ)
    (ha : compatible 24916 a) (hb : compatible 13915 b)
    (hc : compatible 15778 c) (hd : compatible 13253 d) :
    a ≠ b ∧ a ≠ c ∧ a ≠ d := by
  unfold compatible at *
  refine ⟨?_, ?_, ?_⟩ <;> intro e <;> linarith

theorem ratio_threshold (t lo hi : ℝ)
    (ha : compatible 24916 (if 7/11 < t then lo else hi))
    (hc : compatible 15778 (if 7/8 < t then lo else hi))
    (hd : compatible 13253 (if 4/8 < t then lo else hi)) : False := by
  unfold compatible at *
  split_ifs at * <;> linarith

def passes (c : Nat) (v : List Nat) : Bool :=
  decide (5 * (v.map fun x => (x-c)+(c-x)).sum ≤ v.sum)
def choose (sf : Bool) (diam pitch : Nat) : Nat :=
  if sf && decide (2*pitch ≥ diam) then 1527 else 954
-- Diameter and pitch scaled by 10. Fixed literal measurements.
def v0 : List Nat := [1409,1424,1431,1447,1472,1481,1490,1512,1523,1535,1545,1564,1575,1580,1598,1606]
theorem pass0 : passes (choose true 100 70) v0 = true := by decide
def v1 : List Nat := [780,794,801,812,828,836,852,861,873,889,899,909,925,933,955,968]
theorem pass1 : passes (choose true 110 38) v1 = true := by decide
def v2 : List Nat := [986,1005,1022,1042,1059,1074,1091,1114,1128,1151,1174,1191,1209,1230,1249,1259]
theorem pass2 : passes (choose true 110 47) v2 = true := by decide
def v3 : List Nat := [1463,1480,1490,1496,1507,1521,1542,1560,1567,1577,1591,1601,1618,1623,1631,1649]
theorem pass3 : passes (choose true 110 70) v3 = true := by decide
def v4 : List Nat := [932,913,914,900,916,889,898,902,903,903,918,928,941,933,940,953]
theorem pass4 : passes (choose false 70 60) v4 = true := by decide
def v5 : List Nat := [941,959,986,1049,1075,1072,1076,1095,1097,1094,1108,1111,1122,1128,1142,1151]
theorem pass5 : passes (choose false 70 90) v5 = true := by decide
def v6 : List Nat := [744,774,768,780,792,800,812,825,839,845,850,852,865,894,902,911]
theorem pass6 : passes (choose false 80 40) v6 = true := by decide
def v7 : List Nat := [837,842,846,857,872,883,888,895,906,912,922,933,942,955,966,980]
theorem pass7 : passes (choose false 80 50) v7 = true := by decide
def v8 : List Nat := [926,927,918,926,938,936,951,962,971,987,996,1002,1009,1013,1022,1030]
theorem pass8 : passes (choose false 80 60) v8 = true := by decide
def v9 : List Nat := [933,938,939,948,956,963,971,974,982,993,1002,1014,1030,1036,1043,1056]
theorem pass9 : passes (choose false 80 70) v9 = true := by decide
def v10 : List Nat := [988,990,991,1003,1012,1015,1020,1032,1032,1036,1037,1046,1053,1061,1066,1075]
theorem pass10 : passes (choose false 80 80) v10 = true := by decide
def v11 : List Nat := [936,954,959,977,991,1004,1008,1013,1029,1038,1042,1050,1071,1080,1102,1115]
theorem pass11 : passes (choose false 80 90) v11 = true := by decide
theorem observed : v3.sum = 24916 ∧ v1.sum = 13915 ∧ v9.sum = 15778 ∧ v6.sum = 13253 := by decide
#print axioms necessary
#print axioms no_single
#print axioms ratio_threshold
#print axioms observed
#print axioms pass0
#print axioms pass1
#print axioms pass2
#print axioms pass3
#print axioms pass4
#print axioms pass5
#print axioms pass6
#print axioms pass7
#print axioms pass8
#print axioms pass9
#print axioms pass10
#print axioms pass11
