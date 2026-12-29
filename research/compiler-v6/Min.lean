import Std
namespace V6
inductive Field where | a | b | c | d | e
open Field
def bit (x : Nat) : Field → Bool
  | a => x.testBit 4
  | b => x.testBit 3
  | c => x.testBit 2
  | d => x.testBit 1
  | e => x.testBit 0

inductive Tree where
  | leaf (action : Bool)
  | test (i : Field) (l r : Tree)

def run : Tree → Nat → Bool
  | .leaf v, _ => v
  | .test i l r, x => if bit x i then run r x else run l x

abbrev Row := Nat × Bool
def fits (t : Tree) (s : List Row) := ∀ x ∈ s, run t x.1 = x.2
def mixed (s : List Row) := s.any (fun x => x.2) && s.any (fun x => !x.2)
def side (s : List Row) (i : Field) (v : Bool) :=
  s.filter (fun x => bit x.1 i == v)

def join (depth : Bool) (l r : Nat) := 1 + if depth then max l r else l+r
def measure (depth : Bool) : Tree → Nat
  | .leaf _ => 0
  | .test _ l r => join depth (measure depth l) (measure depth r)

def cheapest (f : Field → Nat) := min (f a) (min (f b) (min (f c) (min (f d) (f e))))
theorem cheap (f : Field → Nat) (i : Field) : cheapest f ≤ f i := by
  unfold cheapest
  cases i <;> omega

-- Truncation only weakens this lower bound. Repeated queries are allowed.
def low (depth : Bool) : Nat → List Row → Nat
  | 0, _ => 0
  | n+1, s => if mixed s then cheapest (fun i =>
      join depth (low depth n (side s i false)) (low depth n (side s i true))) else 0

theorem lower (depth : Bool) (n : Nat) (s : List Row) (t : Tree)
    (ok : fits t s) : low depth n s ≤ measure depth t := by
  induction n generalizing t s with
  | zero => exact Nat.zero_le _
  | succ n ih =>
    rw [low]
    split
    next h =>
      cases t with
      | leaf v =>
        simp only [mixed, Bool.and_eq_true, List.any_eq_true] at h
        obtain ⟨⟨x,hx,px⟩,y,hy,py⟩ := h
        have u := ok x hx
        have z := ok y hy
        simp only [run] at u z
        simp [← z,u,px] at py
      | test i l r =>
        apply Nat.le_trans (cheap _ i)
        have hl : fits l (side s i false) := by
          intro x hx
          simp [side] at hx
          simpa [run,hx.2] using ok x hx.1
        have hr : fits r (side s i true) := by
          intro x hx
          simp [side] at hx
          simpa [run,hx.2] using ok x hx.1
        have u := ih _ _ hl
        have v := ih _ _ hr
        cases depth <;> simp only [measure,join,if_true,Bool.false_eq_true,if_false] <;> omega
    next => exact Nat.zero_le _

def checks (t : Tree) (s : List Row) := s.all (fun x => run t x.1 == x.2)
theorem checked (t : Tree) (s : List Row) (h : checks t s = true) : fits t s := by
  simpa [checks,List.all_eq_true,fits] using h
end V6
#print axioms V6.lower
