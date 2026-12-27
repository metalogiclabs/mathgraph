import Mathlib.Data.Real.Sqrt
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

namespace WeightedMoment

/-- Nonnegative weighted raw moments for a finite collection of samples. -/
def moment (k : ℕ) : List (ℝ × ℝ) → ℝ
  | [] => 0
  | p :: xs => p.1 * p.2 ^ k + moment k xs

theorem moment_nonneg (k : ℕ) (xs : List (ℝ × ℝ))
    (h : ∀ p ∈ xs, 0 ≤ p.1 ∧ 0 ≤ p.2) :
    0 ≤ moment k xs := by
  induction xs with
  | nil => simp [moment]
  | cons p xs ih =>
    have hp := h p (by simp)
    have ht := ih (fun q hq => h q (by simp [hq]))
    simpa only [moment] using
      add_nonneg (mul_nonneg hp.1 (pow_nonneg hp.2 k)) ht

/-- Exact nonnegative tangent residual for any nonnegative reference value. -/
theorem tangent_residual (xs : List (ℝ × ℝ)) (r : ℝ)
    (hr : 0 ≤ r) (h : ∀ p ∈ xs, 0 ≤ p.1 ∧ 0 ≤ p.2) :
    0 ≤ 2 * moment 3 xs - 3*r*moment 2 xs + r^3*moment 0 xs := by
  induction xs with
  | nil => simp [moment]
  | cons p xs ih =>
    have ha : 0 ≤ p.1 := (h p (by simp)).1
    have hv : 0 ≤ p.2 := (h p (by simp)).2
    have ht := ih (fun q hq => h q (by simp [hq]))
    calc
      0 ≤ p.1*(p.2-r)^2*(2*p.2+r) +
          (2*moment 3 xs - 3*r*moment 2 xs + r^3*moment 0 xs) :=
        add_nonneg (by positivity) ht
      _ = _ := by
        simp only [moment, pow_zero, mul_one]
        ring

theorem normalized_bound (xs : List (ℝ × ℝ)) (r : ℝ)
    (hr : 0 ≤ r) (h : ∀ p ∈ xs, 0 ≤ p.1 ∧ 0 ≤ p.2)
    (hn : moment 2 xs = r^2 * moment 0 xs) :
    r^3 * moment 0 xs ≤ moment 3 xs := by
  have ht := tangent_residual xs r hr h
  rw [hn] at ht
  nlinarith only [ht]

/-- Universal moment inequality for every finite nonnegative weighted sample
    collection with positive total weight. No fixed number of samples. -/
theorem universal_bound (xs : List (ℝ × ℝ))
    (h : ∀ p ∈ xs, 0 ≤ p.1 ∧ 0 ≤ p.2)
    (h0 : 0 < moment 0 xs) :
    moment 2 xs ^ 3 ≤ moment 0 xs * moment 3 xs ^ 2 := by
  have h2 : 0 ≤ moment 2 xs := moment_nonneg 2 xs h
  let r := Real.sqrt (moment 2 xs / moment 0 xs)
  have hr : 0 ≤ r := Real.sqrt_nonneg _
  have hrsq : r^2 = moment 2 xs / moment 0 xs :=
    Real.sq_sqrt (div_nonneg h2 (le_of_lt h0))
  have hn : moment 2 xs = r^2 * moment 0 xs := by
    rw [hrsq, div_mul_cancel₀ _ (ne_of_gt h0)]
  have hb : r^3 * moment 0 xs ≤ moment 3 xs :=
    normalized_bound xs r hr h hn
  have hlo : 0 ≤ r^3 * moment 0 xs :=
    mul_nonneg (pow_nonneg hr _) (le_of_lt h0)
  have hd := mul_nonneg (sub_nonneg.mpr hb) (add_nonneg (le_trans hlo hb) hlo)
  have hs : (r^3 * moment 0 xs)^2 ≤ moment 3 xs ^ 2 := by
    nlinarith only [hd]
  calc
    moment 2 xs ^ 3 = moment 0 xs * (r^3 * moment 0 xs)^2 := by rw [hn]; ring
    _ ≤ moment 0 xs * moment 3 xs ^ 2 := mul_le_mul_of_nonneg_left hs (le_of_lt h0)

/-- Exact witness of equality at a common value. -/
theorem uniform_moments (weights : List ℝ) (r : ℝ) (k : ℕ) :
    moment k (weights.map fun a => (a,r)) = weights.sum * r^k := by
  induction weights with
  | nil => simp [moment]
  | cons a xs ih =>
    simp only [List.map_cons, moment, List.sum_cons, ih]
    ring

/-- Exact polynomial identity for two samples. -/
theorem two_sample_identity (a b x y : ℝ) :
    (a+b)*(a*x^3+b*y^3)^2 - (a*x^2+b*y^2)^3 =
      a*b*(x-y)^2*(a*x^3*(x+2*y)+b*y^3*(y+2*x)) := by
  ring

/-- Strict ranking is certified exactly when worst case of first interval
    is below best case of second, provided both intervals are nonempty. -/
theorem interval_strict_rank (al ah bl bh : ℝ)
    (ha : al ≤ ah) (hb : bl ≤ bh) :
    (∀ a b : ℝ, al ≤ a → a ≤ ah → bl ≤ b → b ≤ bh → a < b) ↔ ah < bl := by
  constructor
  · intro h
    exact h ah bl ha (le_refl _) (le_refl _) hb
  · intro h a b _ ha' hb' _
    exact lt_of_le_of_lt ha' (lt_of_lt_of_le h hb')

/-- The tangent residual vanishes exactly for a zero-weight sample or a
    sample equal to the reference value. -/
theorem pointwise_zero_iff (a v r : ℝ)
    (hv : 0 ≤ v) (hr : 0 ≤ r) :
    a*(v-r)^2*(2*v+r) = 0 ↔ a = 0 ∨ v = r := by
  constructor
  · intro hz
    rcases mul_eq_zero.mp hz with hleft | hright
    · rcases mul_eq_zero.mp hleft with ha | hsq
      · exact Or.inl ha
      · right
        rw [pow_two] at hsq
        rcases mul_eq_zero.mp hsq with hd | hd
        · exact sub_eq_zero.mp hd
        · exact sub_eq_zero.mp hd
    · right
      linarith only [hright, hv, hr]
  · rintro (ha | hv')
    · simp [ha]
    · simp [hv']

theorem tangent_zero_iff (xs : List (ℝ × ℝ)) (r : ℝ)
    (hr : 0 ≤ r) (h : ∀ p ∈ xs, 0 ≤ p.1 ∧ 0 ≤ p.2) :
    (2*moment 3 xs - 3*r*moment 2 xs + r^3*moment 0 xs = 0) ↔
      ∀ p ∈ xs, p.1 = 0 ∨ p.2 = r := by
  induction xs with
  | nil => simp [moment]
  | cons p xs ih =>
    have ha : 0 ≤ p.1 := (h p (by simp)).1
    have hv : 0 ≤ p.2 := (h p (by simp)).2
    have htail : ∀ q ∈ xs, 0 ≤ q.1 ∧ 0 ≤ q.2 :=
      fun q hq => h q (by simp [hq])
    have hp : 0 ≤ p.1*(p.2-r)^2*(2*p.2+r) := by positivity
    have ht := tangent_residual xs r hr htail
    have hid :
        2*moment 3 (p::xs) - 3*r*moment 2 (p::xs) + r^3*moment 0 (p::xs) =
        p.1*(p.2-r)^2*(2*p.2+r) +
          (2*moment 3 xs - 3*r*moment 2 xs + r^3*moment 0 xs) := by
      simp only [moment, pow_zero, mul_one]
      ring
    rw [hid]
    constructor
    · intro hz q hq
      have hpz : p.1*(p.2-r)^2*(2*p.2+r) = 0 := by linarith only [hz,hp,ht]
      have htz : 2*moment 3 xs - 3*r*moment 2 xs + r^3*moment 0 xs = 0 := by
        linarith only [hz,hp,ht]
      rcases List.mem_cons.mp hq with heq | hq
      · subst q
        exact (pointwise_zero_iff p.1 p.2 r hv hr).mp hpz
      · exact (ih htail).mp htz q hq
    · intro hz
      have hpz := (pointwise_zero_iff p.1 p.2 r hv hr).mpr (hz p (by simp))
      have htz := (ih htail).mpr (fun q hq => hz q (by simp [hq]))
      rw [hpz, htz, add_zero]

/-- Necessary AND sufficient equality condition for the universal bound.
    Only samples with nonzero weight constrain the shared value. -/
theorem universal_bound_eq_iff (xs : List (ℝ × ℝ))
    (h : ∀ p ∈ xs, 0 ≤ p.1 ∧ 0 ≤ p.2)
    (h0 : 0 < moment 0 xs) :
    (moment 2 xs ^ 3 = moment 0 xs * moment 3 xs ^ 2) ↔
      ∀ p ∈ xs, p.1 = 0 ∨ p.2 = Real.sqrt (moment 2 xs / moment 0 xs) := by
  have h2 : 0 ≤ moment 2 xs := moment_nonneg 2 xs h
  let r := Real.sqrt (moment 2 xs / moment 0 xs)
  change _ ↔ ∀ p ∈ xs, p.1 = 0 ∨ p.2 = r
  have hr : 0 ≤ r := Real.sqrt_nonneg _
  have hrsq : r^2 = moment 2 xs / moment 0 xs :=
    Real.sq_sqrt (div_nonneg h2 (le_of_lt h0))
  have hn : moment 2 xs = r^2 * moment 0 xs := by
    rw [hrsq, div_mul_cancel₀ _ (ne_of_gt h0)]
  have hb := normalized_bound xs r hr h hn
  have hlo : 0 ≤ r^3 * moment 0 xs :=
    mul_nonneg (pow_nonneg hr _) (le_of_lt h0)
  have h3 : 0 ≤ moment 3 xs := le_trans hlo hb
  have he : moment 2 xs ^ 3 = moment 0 xs * (r^3*moment 0 xs)^2 := by
    rw [hn]
    ring
  constructor
  · intro heq
    have hprod : moment 0 xs * ((r^3*moment 0 xs)^2 - moment 3 xs ^ 2) = 0 := by
      nlinarith only [he,heq]
    have hsq : (r^3*moment 0 xs)^2 = moment 3 xs ^ 2 := by
      rcases mul_eq_zero.mp hprod with hz | hd
      · exact (ne_of_gt h0 hz).elim
      · exact sub_eq_zero.mp hd
    have hprod' : (r^3*moment 0 xs - moment 3 xs) *
        (r^3*moment 0 xs + moment 3 xs) = 0 := by nlinarith only [hsq]
    have heq3 : r^3*moment 0 xs = moment 3 xs := by
      rcases mul_eq_zero.mp hprod' with hd | hs
      · exact sub_eq_zero.mp hd
      · linarith only [hs,hlo,h3]
    have ht0 : 2*moment 3 xs - 3*r*moment 2 xs + r^3*moment 0 xs = 0 := by
      rw [hn, ← heq3]
      ring
    exact (tangent_zero_iff xs r hr h).mp ht0
  · intro hunif
    have ht0 := (tangent_zero_iff xs r hr h).mpr hunif
    rw [hn] at ht0
    have heq3 : r^3*moment 0 xs = moment 3 xs := by nlinarith only [ht0]
    calc
      moment 2 xs ^ 3 = moment 0 xs * (r^3*moment 0 xs)^2 := he
      _ = moment 0 xs * moment 3 xs ^ 2 := by rw [heq3]

#print axioms moment_nonneg
#print axioms tangent_residual
#print axioms normalized_bound
#print axioms universal_bound
#print axioms uniform_moments
#print axioms two_sample_identity
#print axioms interval_strict_rank
#print axioms pointwise_zero_iff
#print axioms tangent_zero_iff
#print axioms universal_bound_eq_iff

end WeightedMoment
