import Std
namespace Life
-- At each surviving visit, an uninstalled program can wait or discover.
-- After discovery it may remember the fast path or compute generically.
structure Rate where
  generic : Nat
  discovery : Nat
  native : Nat

def active (p : Rate) (w : List Nat) : Nat :=
  min p.generic p.native * w.sum

def cost (p : Rate) : List Nat → Nat → Nat
  | [], _ => 0
  | x::xs, 0 => x*p.discovery + active p (x::xs)
  | x::xs, n+1 => x*p.generic + cost p xs n

-- All deterministic stopping times with only the number of visits observable
-- are represented by how many arrivals are served before the first purchase.
def solve (p : Rate) : List Nat → Nat × Nat
  | [] => (0,0)
  | x::xs =>
    let tail := solve p xs
    let wait := x*p.generic + tail.1
    let buy := x*p.discovery + active p (x::xs)
    if buy < wait then (buy,0) else (wait,tail.2+1)

theorem attained (p : Rate) (w : List Nat) :
    cost p w (solve p w).2 = (solve p w).1 := by
  induction w with
  | nil => rfl
  | cons x xs ih =>
    rw [solve p (x::xs)]
    dsimp only
    split <;> simp [cost,ih]

theorem lower (p : Rate) (w : List Nat) (n : Nat) :
    (solve p w).1 ≤ cost p w n := by
  induction w generalizing n with
  | nil => simp [solve,cost]
  | cons x xs ih =>
    rw [solve p (x::xs)]
    dsimp only
    cases n with
    | zero => rw [cost]; split <;> simp only <;> omega
    | succ n =>
      have h := ih n
      rw [cost]
      split <;> simp only <;> omega

-- After installation, even arbitrary switching cannot beat the cheaper rate.
def switches (p : Rate) : List Nat → List Bool → Nat
  | [], _ => 0
  | x::xs, [] => x*p.generic + switches p xs []
  | x::xs, b::bs => x*(if b then p.native else p.generic) + switches p xs bs

theorem remember (p : Rate) (w : List Nat) (bs : List Bool) :
    active p w ≤ switches p w bs := by
  induction w generalizing bs with
  | nil => simp [active,switches]
  | cons x xs ih =>
    have ga := Nat.mul_le_mul_right x (Nat.min_le_left p.generic p.native)
    have na := Nat.mul_le_mul_right x (Nat.min_le_right p.generic p.native)
    rw [Nat.mul_comm p.generic x] at ga
    rw [Nat.mul_comm p.native x] at na
    have eq : active p (x::xs) = min p.generic p.native * x + active p xs := by
      simp [active,Nat.mul_add]
    rw [eq]
    cases bs with
    | nil => exact Nat.add_le_add ga (ih [])
    | cons b bs =>
      cases b
      · exact Nat.add_le_add ga (ih bs)
      · exact Nat.add_le_add na (ih bs)

def bill (p : Rate) : List Nat → Nat → List Bool → Nat
  | [], _, _ => 0
  | x::xs, 0, bs => x*p.discovery + switches p (x::xs) bs
  | x::xs, n+1, bs => x*p.generic + bill p xs n bs

theorem optimal (p : Rate) (w : List Nat) (n : Nat) (bs : List Bool) :
    cost p w (solve p w).2 ≤ bill p w n bs := by
  rw [attained]
  apply Nat.le_trans (lower p w n)
  induction w generalizing n with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    cases n with
    | zero => exact Nat.add_le_add_left (remember p (x::xs) bs) _
    | succ n => exact Nat.add_le_add_left (ih n) _

-- No rule seeing only the first visit can know both horizons exactly.
example : ¬ ∃ n, cost ⟨3,3,1⟩ [1] n = 3 ∧ cost ⟨3,3,1⟩ [1,1] n = 5 := by
  rintro ⟨n,h,k⟩
  cases n with
  | zero => simp [cost,active] at h
  | succ n => cases n <;> simp [cost,active] at k
end Life
#print axioms Life.optimal
#print axioms Life.attained
