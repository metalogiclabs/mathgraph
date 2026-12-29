import Cost
namespace Sensor
abbrev Row := Nat → Bool
def Agree (s : List Nat) (x y : Row) := ∀ i ∈ s, x i = y i
def Enough (f : Row → Bool) (s : List Nat) :=
  ∀ x y, Agree s x y → f x = f y
def Essential (f : Row → Bool) (i : Nat) :=
  ∃ x y : Row, (∀ j, j ≠ i → x j = y j) ∧ f x ≠ f y

theorem required (f : Row → Bool) (s : List Nat) (h : Enough f s)
    (i : Nat) (e : Essential f i) : i ∈ s := by
  obtain ⟨x,y,a,b⟩ := e
  apply Classical.byContradiction
  intro missing
  apply b
  apply h
  intro j hj
  apply a
  intro eq
  exact missing (eq ▸ hj)

-- Remove any coordinate without a distinguishing pair.
theorem prune (f : Row → Bool) (s : List Nat) (h : Enough f s)
    (i : Nat) (e : ¬ Essential f i) : Enough f (s.erase i) := by
  intro x y a
  let z : Row := fun j => if j = i then y j else x j
  have b : f x = f z := by
    apply Classical.byContradiction
    intro bad
    exact e ⟨x,z,fun j hj => by simp [z,hj],bad⟩
  rw [b]
  apply h
  intro j hj
  by_cases eq : j = i
  · simp [z,eq]
  · simpa [z,eq] using a j ((List.mem_erase_of_ne eq).mpr hj)

theorem least (f : Row → Bool) (s : List Nat) (h : Enough f s)
    (cert : ∀ i ∈ s, Essential f i) :
    Enough f s ∧ ∀ t, Enough f t → ∀ i ∈ s, i ∈ t := by
  refine ⟨h, ?_⟩
  intro t ok i hi
  exact required f t ok i (cert i hi)

open Cost
-- Compilation is valid if telemetry realizes the calibrated relation.
theorem transfer (t : Word) (bound : ∀ a ∈ t, a < 3) (raw : Word → Row)
    (f : Row → Bool) (law : ∀ w, f (raw w) = away t w) :
    hits t (execute (fun w => f (raw w)) (design [] t.length)) := by
  have eq : (fun w => f (raw w)) = away t := funext law
  rw [eq,budget,recover t bound]
  exact own t

-- Minimax comparison between binary questions with the same total population.
theorem balanced (a b c d : Nat) (total : a+b = c+d)
    (near : a ≤ b+1 ∧ b ≤ a+1) : max a b ≤ max c d := by omega
#print axioms least
#print axioms prune
#print axioms transfer
#print axioms balanced

-- Even unlimited free access to the projected sensor cannot help
-- against a legal encoding that makes its readings constant.
def panel (s : List Nat) (r : Row) : Row := fun i => if i ∈ s then r i else false

theorem robust (n : Nat) (xs : List Word) (nd : xs.Nodup)
    (len : ∀ t ∈ xs, t.length = n) (big : 2*n+1 < xs.length)
    (f : Row → Bool) (s : List Nat) (planner : (Word → Row) → Plan)
    (budgeted : ∀ obs, (negatives (planner obs)).length ≤ 2*n+1)
    (works : ∀ t ∈ xs, ∀ raw : Word → Row,
      (∀ w, f (raw w) = away t w) →
      finds t (planner (fun w => panel s (raw w)))) :
    Enough f s := by
  intro x y eq
  apply Classical.byContradiction
  intro diff
  have same : panel s x = panel s y := by
    funext i
    by_cases hi : i ∈ s
    · simp [panel,hi,eq i hi]
    · simp [panel,hi]
  let obs : Word → Row := fun _ => panel s x
  have all : ∀ t ∈ xs, finds t (planner obs) := by
    intro t ht
    let raw : Word → Row := fun w => if away t w = f x then x else y
    have law : ∀ w, f (raw w) = away t w := by
      intro w
      simp only [raw]
      split
      · exact (by assumption : away t w = f x).symm
      · rename_i h
        exact (by decide : ∀ a b c : Bool, a ≠ b → c ≠ a → b = c) _ _ _ diff h
    have e : (fun w => panel s (raw w)) = obs := by
      funext w
      dsimp [raw,obs]
      split
      · rfl
      · exact same.symm
    have ok := works t ht raw law
    rw [e] at ok
    exact ok
  have count := adaptive n xs nd len (planner obs) all
  have limit := budgeted obs
  omega
#print axioms robust
end Sensor
