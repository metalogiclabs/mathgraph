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

-- After fixing a winner and its score, each rival must individually
-- fail to displace it. For a new feature every candidate must be far.
-- This theorem concerns independent local possibilities, with a
-- disclosure revealing one entire local record.
section
variable {I R : Type} (possible safe : I → R → Prop) (actual : I → R)

def needed (i : I) := ∃ r, possible i r ∧ ¬ safe i r

def certifies (reveal : I → Prop) :=
  ∀ f : I → R, (∀ i, possible i (f i)) →
    (∀ i, reveal i → f i = actual i) → ∀ i, safe i (f i)

theorem leastDisclosure (ha : ∀ i, possible i (actual i))
    (hs : ∀ i, safe i (actual i)) (reveal : I → Prop) :
    certifies possible safe actual reveal ↔
      ∀ i, needed possible safe i → reveal i := by
  classical
  constructor
  · intro cert i need
    obtain ⟨r, hp, hn⟩ := need
    apply Classical.byContradiction
    intro hidden
    let f := fun j => if j = i then r else actual j
    have fp : ∀ j, possible j (f j) := by
      intro j
      by_cases h : j = i
      · subst j
        simpa [f] using hp
      · simpa [f, h] using ha j
    have fr : ∀ j, reveal j → f j = actual j := by
      intro j hj
      have h : j ≠ i := fun e => hidden (e ▸ hj)
      simp [f, h]
    exact hn (by simpa [f] using cert f fp fr i)
  · intro includeAll f fp fr i
    apply Classical.byContradiction
    intro bad
    have h := fr i (includeAll i ⟨f i, fp i, bad⟩)
    exact bad (by rw [h]; exact hs i)

#print axioms leastDisclosure
end

-- Integer ticks, common nonnegative error budget e. Intervals are closed.
def near (x y e : Nat) := x ≤ y + e ∧ y ≤ x + e

theorem commonRange (a b e : Nat) :
    (∃ r, near a r e ∧ near b r e) ↔ near a b (2*e) := by
  unfold near
  constructor
  · rintro ⟨r, h, g⟩
    omega
  · intro h
    exact ⟨(a+b)/2, by omega⟩

-- A pair of actual ranges is guaranteed to trigger rejection exactly
-- when the true gap exceeds four times the measurement error bound.
theorem robustVeto (x y e : Nat) :
    (∀ a b, near x a e → near y b e → ¬ near a b (2*e)) ↔
    ¬ near x y (4*e) := by
  unfold near
  constructor
  · intro h overlap
    exact h ((3*x+y)/4) ((x+3*y)/4) (by omega) (by omega) (by omega)
  · intro h a b ha hb
    omega

#print axioms commonRange
#print axioms robustVeto


-- If one static landmark can generate at most one return per scan, a
-- group assigned to the same ID has at most one correct member.
theorem collision {T : Type} [DecidableEq T] (xs : List T) (a : T)
    (h : xs.Nodup) : xs.length ≤ (xs.filter (· != a)).length + 1 := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨notin, nodup⟩ := List.nodup_cons.mp h
    by_cases e : x = a
    · subst x
      have same : xs.filter (· != a) = xs := by
        apply List.filter_eq_self.mpr
        intro y hy
        have ne : y ≠ a := by
          intro eq
          exact notin (eq ▸ hy)
        simp [ne]
      simp [same]
    · have bound := ih nodup
      simp [e] <;> omega

#print axioms collision

end Evidence
