import Source
open Source
namespace Language

inductive Sig where
  | unit
  | atom (v : Nat)
  | join (a b c : Sig)
  deriving DecidableEq

-- Retain all source observables, irrespective of branch reachability.
def observe : Expr → Nat → Sig
  | .lit _, _ => .unit
  | .node _ a b c, i => .join (observe a i) (observe b i) (observe c i)
  | e,i => .atom (value e i)

def admitted (e : Expr) (p : Nat → Nat) : Prop :=
  ∀ i j, observe e i = observe e j → p i = p j

theorem source_admitted (e : Expr) : admitted e (value e) := by
  induction e with
  | lit => intro i j _; rfl
  | residue | equal | lessThan =>
    intro i j h
    exact Sig.atom.inj h
  | node f a b c ia ib ic =>
    intro i j h
    have t := Sig.join.inj h
    simp only [value, ia _ _ t.1, ib _ _ t.2.1, ic _ _ t.2.2]

theorem observed_stable (e : Expr) (n d : Nat) (hn : cut e ≤ n) (hd : cycle e ∣ d) :
    observe e (n+d) = observe e n := by
  induction e with
  | lit => rfl
  | residue | equal | lessThan => exact congrArg Sig.atom (stable _ _ _ hn hd)
  | node f a b c ia ib ic =>
    simp only [cut] at hn
    simp only [cycle] at hd
    have bc := Nat.dvd_trans (Nat.dvd_lcm_right _ _) hd
    simp only [observe, ia (by omega) (Nat.dvd_trans (Nat.dvd_lcm_left _ _) hd),
      ib (by omega) (Nat.dvd_trans (Nat.dvd_lcm_left _ _) bc),
      ic (by omega) (Nat.dvd_trans (Nat.dvd_lcm_right _ _) bc)]

def covers (e : Expr) (xs : List Nat) :=
  ∀ i, ∃ j ∈ xs, observe e i = observe e j

theorem finite (e : Expr) : covers e (List.range (cut e + cycle e)) := by
  intro i
  refine ⟨key e i,List.mem_range.mpr (bounded e i),?_⟩
  unfold key
  split
  · rfl
  · have := Nat.mod_add_div (i-cut e) (cycle e)
    have h := observed_stable e (cut e + (i-cut e)%cycle e)
      (cycle e * ((i-cut e)/cycle e)) (by omega) (Nat.dvd_mul_right _ _)
    rw [show cut e + (i-cut e)%cycle e + cycle e * ((i-cut e)/cycle e) = i by omega] at h
    exact h

def determines (e : Expr) (xs : List Nat) :=
  ∀ p q, admitted e p → admitted e q → (∀ i ∈ xs, p i = q i) → p = q

theorem exact (e : Expr) (xs : List Nat) : determines e xs ↔ covers e xs := by
  constructor
  · intro det i
    apply Classical.byContradiction
    intro miss
    let p := fun n => if observe e i = observe e n then 1 else 0
    have hp : admitted e p := by
      intro x y h
      simp only [p,h]
    have he := det p (fun _ => 0) hp (fun _ _ _ => rfl) (by
      intro j hj
      have h : observe e i ≠ observe e j := fun eq => miss ⟨j,hj,eq⟩
      simp [p,h])
    have := congrFun he i
    simp [p] at this
  · intro cov p q hp hq h
    funext i
    obtain ⟨j,hj,eq⟩ := cov i
    exact (hp i j eq).trans ((h j hj).trans (hq i j eq).symm)
#print axioms source_admitted
#print axioms finite
#print axioms exact
end Language
