import Std

namespace Inquiry
-- A world is a completion of the selected source constraints. An answer
-- is consequential only if it changes what the downstream user can see.
universe u v w
variable {M : Type u} {A : Type v} {Q : Type w}

def Decides (live : M → Prop) (use : M → A) (ask : Q → M → Bool)
    (keep : Q → Prop) : Prop :=
  ∀ x y, live x → live y → (∀ q, keep q → ask q x = ask q y) → use x = use y

def Gap (live : M → Prop) (use : M → A) (ask : Q → M → Bool)
    (keep : Q → Prop) : Prop :=
  ∃ x y, live x ∧ live y ∧ use x ≠ use y ∧ ∀ q, keep q → ask q x = ask q y

theorem gap_iff (live : M → Prop) (use : M → A) (ask : Q → M → Bool)
    (keep : Q → Prop) : ¬ Decides live use ask keep ↔ Gap live use ask keep := by
  constructor
  · intro h
    apply Classical.byContradiction
    intro none
    apply h
    intro x y hx hy agree
    exact Classical.byContradiction fun ne => none ⟨x,y,hx,hy,ne,agree⟩
  · rintro ⟨x,y,hx,hy,ne,e⟩ ok
    exact ne (ok x y hx hy e)

-- Necessity of a question is a stronger claim than usefulness.
theorem essential (live : M → Prop) (use : M → A) (ask : Q → M → Bool)
    (q : Q) : (∀ keep, Decides live use ask keep → keep q) ↔
      Gap live use ask (fun j => j ≠ q) := by
  rw [← gap_iff]
  constructor
  · exact fun h ok => h _ ok rfl
  · intro h keep ok
    apply Classical.byContradiction
    intro missing
    apply h
    exact fun x y a b agree => ok x y a b fun j hj =>
      agree j (fun e => missing (e ▸ hj))

-- Candidate generation over the live version space.
def split [DecidableEq A] (use : M → A) (ask : Q → M → Bool)
    (q : Q) (p : M × M) : Bool :=
  decide (use p.1 ≠ use p.2) && decide (ask q p.1 ≠ ask q p.2)

def discover [DecidableEq A] (pairs : List (M × M)) (menu : List Q)
    (use : M → A) (ask : Q → M → Bool) :=
  menu.filter (fun q => pairs.any (split use ask q))

theorem discovery [DecidableEq A] (pairs : List (M × M)) (menu : List Q)
    (use : M → A) (ask : Q → M → Bool) (q : Q) :
    q ∈ discover pairs menu use ask ↔ q ∈ menu ∧
    ∃ p ∈ pairs, use p.1 ≠ use p.2 ∧ ask q p.1 ≠ ask q p.2 := by
  simp [discover,split,List.any_eq_true]

theorem invariant (live : M → Prop) (answer : A) (ask : Q → M → Bool) :
    Decides live (fun _ => answer) ask (fun _ => False) :=
  fun _ _ _ _ _ => rfl

-- Finite replay after merging duplicate/complement questions. Each word
-- encodes exactly one receiver outcome via its n Boolean answer columns.
abbrev Answer (n : Nat) := Fin n → Bool
def readWord (n z : Nat) : Answer n := fun i => z.testBit i.val
def occurs (n : Nat) (rows : List Nat) (v : Answer n) :=
  ∃ z ∈ rows, readWord n z = v

theorem exact_basis (n : Nat) (rows : List Nat)
    (z : 0 ∈ rows) (units : ∀ i : Fin n, (2:Nat)^i.val ∈ rows)
    (keep : Fin n → Prop) :
    Decides (occurs n rows) id (fun i v => v i) keep ↔ ∀ i, keep i := by
  constructor
  · intro ok i
    apply Classical.byContradiction
    intro missing
    have eq := ok (readWord n 0) (readWord n (2^i.val))
      ⟨0,z,rfl⟩ ⟨_,units i,rfl⟩ (by
        intro j h
        have ne : i.val ≠ j.val := fun e => missing ((Fin.ext e : i = j).symm ▸ h)
        simp [readWord,Nat.testBit_two_pow,ne,Ne.symm ne])
    have e := congrFun eq i
    simp [readWord,Nat.testBit_two_pow] at e
  · intro h x y _ _ e
    exact funext fun i => e i (h i)

#print axioms gap_iff
#print axioms essential
#print axioms discovery
#print axioms invariant
#print axioms exact_basis
end Inquiry
