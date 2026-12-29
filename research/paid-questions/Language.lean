import Std
namespace Language
abbrev Q := Nat × Nat
def yes (s : List Nat) (q : Q) := s.filter (fun i => q.1.testBit i)
def no (s : List Nat) (q : Q) := s.filter (fun i => !(q.1.testBit i))
def fee (q : Q) := 10 + q.2

-- An inhabitant gives a finite adaptive strategy for exact identification.
inductive Wins (qs : List Q) : List Nat → Nat → Prop
| leaf {s b} : s.length ≤ 1 → Wins qs s b
| ask {s b q} : q ∈ qs → fee q ≤ b →
    Wins qs (yes s q) (b - fee q) → Wins qs (no s q) (b - fee q) → Wins qs s b

def fits (qs : List Q) : Nat → List Nat → Nat → Bool
| 0,s,_ => decide (s.length ≤ 1)
| k+1,s,b => decide (s.length ≤ 1) || qs.any (fun q =>
    decide (fee q ≤ b) && fits qs k (yes s q) (b-fee q) && fits qs k (no s q) (b-fee q))

theorem exactFit (qs : List Q) (k : Nat) (s : List Nat) (b : Nat) (h : b < 10*(k+1)) :
    fits qs k s b = true ↔ Wins qs s b := by
  induction k generalizing s b with
  | zero =>
    simp only [fits,decide_eq_true_eq]
    refine ⟨Wins.leaf,?_⟩
    intro w
    cases w with
    | leaf a => exact a
    | ask _ a _ _ => unfold fee at a; omega
  | succ k ih =>
    simp only [fits,Bool.or_eq_true,List.any_eq_true,Bool.and_eq_true,decide_eq_true_eq]
    constructor
    · rintro (a|⟨q,m,⟨p,l⟩,r⟩)
      · exact Wins.leaf a
      · have u : b - fee q < 10*(k+1) := by unfold fee; omega
        exact Wins.ask m p ((ih _ _ u).mp l) ((ih _ _ u).mp r)
    · intro w
      cases w with
      | leaf a => exact Or.inl a
      | @ask s b q m p l r =>
        have u : b - fee q < 10*(k+1) := by unfold fee; omega
        exact Or.inr ⟨q,m,⟨p,(ih _ _ u).mpr l⟩,(ih _ _ u).mpr r⟩

theorem weaken {a z : List Q} {s : List Nat} {b d : Nat}
    (w : Wins a s b) (sub : ∀ q ∈ a, q ∈ z) (le : b ≤ d) : Wins z s d := by
  induction w generalizing d with
  | leaf h => exact Wins.leaf h
  | ask m p _ _ l r =>
    exact Wins.ask (sub _ m) (Nat.le_trans p le)
      (l (Nat.sub_le_sub_right le _)) (r (Nat.sub_le_sub_right le _))

-- All restricted growth strings on four positions, one per unlabeled partition.
def rows := [0,1].flatMap fun b => (List.range (b+2)).flatMap fun c =>
  (List.range (max b c + 2)).map fun d => [0,b,c,d]
def worlds := List.range rows.length
def mask (p : List Nat → Bool) := worlds.foldl (fun m i =>
    if p rows[i]! then m + 2^i else m) 0
def pairs : List Q := (List.range 4).flatMap fun j =>
  (List.range j).map fun i => (mask (fun v => v[i]! == v[j]!),0)
def pattern (x y z : Nat) :=
  if x = y then (if y = z then 3 else 0) else if x = z then 1 else if y = z then 2 else 4
def added (code : Nat) : List Q := (List.range 4).flatMap fun i =>
  (List.range 4).flatMap fun j => (List.range 4).filterMap fun k =>
    if i == j || j == k || k == i then none else
    some (mask (fun v => code.testBit (pattern v[i]! v[j]! v[k]!)),1)
def winner := pairs ++ added 11
def unionQ := (pairs ++ ((List.range 15).flatMap (fun i => added (i+1)))).eraseDups
theorem upper0 : Wins pairs worlds 60 :=
  (exactFit _ 6 _ _ (by decide)).mp (by native_decide)
theorem upper1 : Wins winner worlds 42 :=
  (exactFit _ 4 _ _ (by decide)).mp (by native_decide)
theorem lower0 : ¬ Wins pairs worlds 59 := by
  rw [← exactFit pairs 5 worlds 59 (by decide)]
  native_decide
theorem lower1 : ¬ Wins unionQ worlds 41 := by
  rw [← exactFit unionQ 4 worlds 41 (by decide)]
  native_decide
theorem included : ∀ q ∈ winner, q ∈ unionQ := by native_decide

-- Synthesis and verification are one-time tariffs. Runs are independent
-- adversarial instances. The deployed plan can use ANY subset of unionQ.
def Paid (i v r t : Nat) : Prop :=
  (∃ d, Wins pairs worlds d ∧ r*d ≤ t) ∨
  (∃ qs d, (∀ q ∈ qs, q ∈ unionQ) ∧ Wins qs worlds d ∧ i+v+r*d ≤ t)
theorem optimal (i v r t : Nat) :
    Paid i v r t ↔ min (r*60) (i+v+r*42) ≤ t := by
  constructor
  · rintro (⟨d,w,h⟩|⟨qs,d,sub,w,h⟩)
    · have l : 60 ≤ d := by
        apply Nat.le_of_not_gt
        intro g
        exact lower0 (weaken w (fun _ m => m) (by omega))
      have := Nat.mul_le_mul_left r l
      omega
    · have l : 42 ≤ d := by
        apply Nat.le_of_not_gt
        intro g
        exact lower1 (weaken w sub (by omega))
      have := Nat.mul_le_mul_left r l
      omega
  · intro h
    by_cases c : r*60 ≤ t
    · exact Or.inl ⟨60,upper0,c⟩
    · exact Or.inr ⟨winner,42,included,upper1,by omega⟩

theorem breakEven (r : Nat) :
    217500 + 6553 + r*42 < r*60 ↔ 12448 ≤ r := by omega
#print axioms exactFit
#print axioms optimal
#print axioms breakEven
end Language
