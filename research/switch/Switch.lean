import Std
namespace Switch
abbrev W := List Bool
-- A two-phase workload. The fixed valid core separates opening and closing blocks.
def permitted (two : Bool) (u : W) := two = true ∨ ∀ b ∈ u, b = false
def spec (start loop two : Bool) (u v : W) : Prop :=
  permitted two u ∧ (u = [] ∨ (start = true ∧ (loop = true ∨ u.length = 1))) ∧ v = u.reverse

inductive Family where
  | finite | counter | stack
  deriving DecidableEq, Repr

def choose (start loop two : Bool) : Family :=
  if start && loop then (if two then .stack else .counter) else .finite

def small (start : Bool) (u : W) : Nat :=
  match u with
  | [] => 0
  | [false] => if start then 1 else 2
  | _ => 2

def predicts (start : Bool) (m : Family) (u v : W) : Prop :=
  match m with
  | .finite => small start u = small true v ∧ small start u ≠ 2
  | .counter => permitted false u ∧ permitted false v ∧ u.length = v.length
  | .stack => v = u.reverse

theorem same (u v : W) (hu : permitted false u) (hv : permitted false v)
    (e : u.length = v.length) : u = v := by
  simp [permitted] at hu hv
  induction u generalizing v with
  | nil => simpa using e.symm
  | cons a u ih =>
    cases v with
    | nil => simp at e
    | cons b v =>
      simp at hu hv e
      rw [hu.1,hv.1,ih v e hu.2 hv.2]

theorem adequate (start loop two : Bool) (shape : two = true → start = true ∧ loop = true)
    (u v : W) : predicts start (choose start loop two) u v ↔ spec start loop two u v := by
  by_cases h : start = true ∧ loop = true
  · obtain ⟨rfl,rfl⟩ := h
    cases two
    · simp only [choose, Bool.true_and, ite_true, Bool.false_eq_true, ite_false,
        predicts, spec, true_or, and_true, true_and, or_true]
      constructor
      · rintro ⟨hu,hv,e⟩
        exact ⟨hu,same v u.reverse hv (by simpa [permitted] using hu) (by simp [e])⟩
      · rintro ⟨hu,rfl⟩
        exact ⟨hu,by simpa [permitted] using hu, by simp⟩
    · simp [predicts,choose,spec,permitted]
  · have ht : two = false := by cases two <;> simp_all
    subst two
    have hc : choose start loop false = .finite := by simp [choose,h]
    rw [hc]
    have hm : ∀ x : W, small start x ≠ 2 ↔ x = [] ∨ (start = true ∧ x = [false]) := by
      intro x
      match x with
      | [] => simp [small]
      | [a] => cases a <;> cases start <;> simp [small]
      | a::b::z => cases a <;> simp [small]
    have hv : ∀ x : W, small true x ≠ 2 ↔ x = [] ∨ x = [false] := by
      intro x
      match x with
      | [] => simp [small]
      | [a] => cases a <;> simp [small]
      | a::b::z => cases a <;> simp [small]
    constructor
    · rintro ⟨eq,ne⟩
      have a := (hm u).mp ne
      have b := (hv v).mp (eq ▸ ne)
      rcases a with rfl | ⟨hs,rfl⟩ <;> rcases b with rfl | rfl <;> simp_all [small,spec,permitted]
    · rintro ⟨hp,ha,rfl⟩
      rcases ha with rfl|⟨hs,hl⟩
      · simp [predicts,small]
      have one := hl.resolve_left (fun e => h ⟨hs,e⟩)
      have eu := same u [false] hp (by simp [permitted]) one
      simp [eu,predicts,small,hs]

def finiteMemory (s l t : Bool) := ∃ reps : List W,
  ∀ u : W, ∃ w ∈ reps, ∀ v, spec s l t u v ↔ spec s l t w v

theorem distinct (two : Bool) (u w : W) (ok : permitted two u)
    (agree : ∀ v, spec true true two u v ↔ spec true true two w v) : u = w := by
  have e := ((agree u.reverse).mp ⟨ok,by simp,rfl⟩).2.2
  simpa using congrArg List.reverse e

theorem obstruction (two : Bool) : ¬ finiteMemory true true two := by
  rintro ⟨reps,h⟩
  let n := (reps.map List.length).sum
  let u := List.replicate (n+1) false
  obtain ⟨w,hw,e⟩ := h u
  have eq := distinct two u w (by simp [permitted,u]) e
  have bound : ∀ xs : List W, w ∈ xs → w.length ≤ (xs.map List.length).sum := by
    intro xs
    induction xs with
    | nil => simp
    | cons a xs ih =>
      simp only [List.mem_cons,List.map_cons,List.sum_cons]
      rintro (rfl|mem)
      · omega
      · have := ih mem
        omega
  have le : w.length ≤ n := bound reps hw
  rw [← eq] at le
  simp [u] at le
  omega

theorem depthFails :
    ¬ ∃ g : Nat → W → Prop, ∀ u v, spec true true true u v ↔ g u.length v := by
  rintro ⟨g,h⟩
  have eq := distinct true [true,false] [false,true] (by simp [permitted])
      (fun v => (h _ v).trans (h [false,true] v).symm)
  contradiction

#print axioms adequate
#print axioms obstruction
#print axioms depthFails
end Switch

namespace Switch
theorem finiteCase (s l : Bool) (h : ¬(s = true ∧ l = true)) : finiteMemory s l false := by
  have eq := adequate s l false (by simp)
  have pick : choose s l false = .finite := by simp [choose,h]
  refine ⟨[[],[false],[true]],fun u => ?_⟩
  suffices ∃ w ∈ ([[],[false],[true]] : List W), small s u = small s w by
    obtain ⟨w,mem,e⟩ := this
    exact ⟨w,mem,fun v => by rw [← eq,← eq,pick]; simp [predicts,e]⟩
  match u with
  | [] => exact ⟨[],by simp,rfl⟩
  | [false] => exact ⟨[false],by simp,rfl⟩
  | [true] => exact ⟨[true],by simp,rfl⟩
  | a::b::xs => exact ⟨[true],by simp,by cases a <;> rfl⟩
#print axioms finiteCase
end Switch
