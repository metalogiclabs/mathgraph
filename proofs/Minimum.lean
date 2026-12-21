import Init
namespace Learned
abbrev W := List Nat
structure Machine (n : Nat) where
  start : Fin n
  initial : W
  step : Fin n → Nat → Fin n × W
  final : Fin n → W
variable {n : Nat}
def scan (m : Machine n) (q : Fin n) (out : W) : W → Fin n × W
  | [] => (q,out)
  | x :: xs =>
    let t := m.step q x
    scan m t.1 (out ++ t.2) xs
def run (m : Machine n) (x : W) := scan m m.start m.initial x
def value (m : Machine n) (x : W) :=
  (run m x).2 ++ m.final (run m x).1
def atState (m : Machine n) (x : W) := (run m x).1

theorem offset (m : Machine n) (q : Fin n) (a b w : W) :
    scan m q (a ++ b) w =
      ((scan m q b w).1, a ++ (scan m q b w).2) := by
  induction w generalizing q b with
  | nil => rfl
  | cons x xs ih =>
    simp only [scan, List.append_assoc]
    exact ih _ _
theorem concat (m : Machine n) (q : Fin n) (a x y : W) :
    scan m q a (x ++ y) = scan m (scan m q a x).1 (scan m q a x).2 y := by
  induction x generalizing q a with
  | nil => rfl
  | cons _ _ ih => exact ih _ _
theorem length_add (m : Machine n) (x y : W) :
    (value m (x ++ y)).length = (run m x).2.length +
      ((scan m (atState m x) [] y).2 ++ m.final (scan m (atState m x) [] y).1).length := by
  have h := offset m (atState m x) (run m x).2 [] y
  rw [List.append_nil] at h
  have e : run m (x ++ y) = scan m (atState m x) (run m x).2 y := concat m _ _ _ _
  rw [value, e, h]
  simp [List.append_assoc]
theorem separate (m : Machine n) (x y z : W)
    (h : atState m x = atState m y) :
    (value m (x ++ z)).length + (value m y).length =
    (value m (y ++ z)).length + (value m x).length := by
  rw [length_add, length_add]
  have e : (m.final (run m x).1).length = (m.final (run m y).1).length :=
    congrArg (fun q => (m.final q).length) h
  rw [h, value, value, List.length_append, List.length_append]
  simp only [List.length_append]
  omega

set_option maxRecDepth 8000
set_option maxHeartbeats 4000000
def Fits (m : Machine n) (samples : List (W × W)) : Prop :=
  ∀ t ∈ samples, value m t.1 = t.2

def sourceData : List (W × W) := [([],[]),([0],[]),([1],[1]),([0, 0],[]),([0, 1],[0, 1]),([1, 0],[1]),([1, 1],[1, 1]),([0, 0, 0],[]),([0, 0, 1],[0, 1]),([0, 1, 0],[0, 1]),([0, 1, 1],[0, 1, 1]),([1, 0, 0],[1]),([1, 0, 1],[1, 0, 1]),([1, 1, 0],[1, 1]),([1, 1, 1],[1, 1, 1]),([0, 0, 0, 0],[]),([0, 0, 0, 1],[0, 1]),([0, 0, 1, 0],[0, 1]),([0, 0, 1, 1],[0, 1, 1]),([0, 1, 0, 0],[0, 1]),([0, 1, 0, 1],[0, 1, 0, 1]),([0, 1, 1, 0],[0, 1, 1]),([0, 1, 1, 1],[0, 1, 1, 1]),([1, 0, 0, 0],[1]),([1, 0, 0, 1],[1, 0, 1]),([1, 0, 1, 0],[1, 0, 1]),([1, 0, 1, 1],[1, 0, 1, 1]),([1, 1, 0, 0],[1, 1]),([1, 1, 0, 1],[1, 1, 0, 1]),([1, 1, 1, 0],[1, 1, 1]),([1, 1, 1, 1],[1, 1, 1, 1]),([0, 0, 0, 0, 0],[]),([0, 0, 0, 0, 1],[0, 1]),([0, 0, 0, 1, 0],[0, 1]),([0, 0, 0, 1, 1],[0, 1, 1]),([0, 0, 1, 0, 0],[0, 1]),([0, 0, 1, 0, 1],[0, 1, 0, 1]),([0, 0, 1, 1, 0],[0, 1, 1]),([0, 0, 1, 1, 1],[0, 1, 1, 1]),([0, 1, 0, 0, 0],[0, 1]),([0, 1, 0, 0, 1],[0, 1, 0, 1]),([0, 1, 0, 1, 0],[0, 1, 0, 1]),([0, 1, 0, 1, 1],[0, 1, 0, 1, 1]),([0, 1, 1, 0, 0],[0, 1, 1]),([0, 1, 1, 0, 1],[0, 1, 1, 0, 1]),([0, 1, 1, 1, 0],[0, 1, 1, 1]),([0, 1, 1, 1, 1],[0, 1, 1, 1, 1]),([1, 0, 0, 0, 0],[1]),([1, 0, 0, 0, 1],[1, 0, 1]),([1, 0, 0, 1, 0],[1, 0, 1]),([1, 0, 0, 1, 1],[1, 0, 1, 1]),([1, 0, 1, 0, 0],[1, 0, 1]),([1, 0, 1, 0, 1],[1, 0, 1, 0, 1]),([1, 0, 1, 1, 0],[1, 0, 1, 1]),([1, 0, 1, 1, 1],[1, 0, 1, 1, 1]),([1, 1, 0, 0, 0],[1, 1]),([1, 1, 0, 0, 1],[1, 1, 0, 1]),([1, 1, 0, 1, 0],[1, 1, 0, 1]),([1, 1, 0, 1, 1],[1, 1, 0, 1, 1]),([1, 1, 1, 0, 0],[1, 1, 1]),([1, 1, 1, 0, 1],[1, 1, 1, 0, 1]),([1, 1, 1, 1, 0],[1, 1, 1, 1]),([1, 1, 1, 1, 1],[1, 1, 1, 1, 1])]
def sourceMachine : Machine 2 where
  start := 0
  initial := []
  final := fun _ => []
  step := fun q c => match q.val, c with
    | 0, 0 => (1, [])
    | 0, 1 => (0, [1])
    | 1, 0 => (1, [])
    | 1, 1 => (0, [0, 1])
    | _, _ => (0, [])
theorem sourceUpper : Fits sourceMachine sourceData := by
  have h : sourceData.all (fun t => value sourceMachine t.1 == t.2) = true := by decide +kernel
  intro t ht
  simpa using List.all_eq_true.mp h t ht
theorem sourceLower (m : Machine n) (h : Fits m sourceData) : 2 ≤ n := by
  have d01 : (atState m []).val ≠ (atState m [0]).val := by
    intro eq
    have bad := separate m [] [0] [1] (Fin.ext eq)
    simp only [List.cons_append, List.nil_append] at bad
    have v0 : value m [1] = [1] := h ([1], [1]) (by decide +kernel)
    rw [v0] at bad
    have v1 : value m [0] = [] := h ([0], []) (by decide +kernel)
    rw [v1] at bad
    have v2 : value m [0, 1] = [0, 1] := h ([0, 1], [0, 1]) (by decide +kernel)
    rw [v2] at bad
    have v3 : value m [] = [] := h ([], []) (by decide +kernel)
    rw [v3] at bad
    contradiction
  have lt0 := (atState m []).isLt
  have lt1 := (atState m [0]).isLt
  omega
#print axioms sourceUpper
#print axioms sourceLower

def targetData : List (W × W) := [([],[]),([0],[]),([1],[1]),([0, 0],[]),([0, 1],[1]),([1, 0],[1]),([1, 1],[1, 1]),([0, 0, 0],[]),([0, 0, 1],[1]),([0, 1, 0],[1]),([0, 1, 1],[1, 1]),([1, 0, 0],[1]),([1, 0, 1],[1, 0, 1]),([1, 1, 0],[1, 1]),([1, 1, 1],[1, 1, 1]),([0, 0, 0, 0],[]),([0, 0, 0, 1],[1]),([0, 0, 1, 0],[1]),([0, 0, 1, 1],[1, 1]),([0, 1, 0, 0],[1]),([0, 1, 0, 1],[1, 0, 1]),([0, 1, 1, 0],[1, 1]),([0, 1, 1, 1],[1, 1, 1]),([1, 0, 0, 0],[1]),([1, 0, 0, 1],[1, 0, 1]),([1, 0, 1, 0],[1, 0, 1]),([1, 0, 1, 1],[1, 0, 1, 1]),([1, 1, 0, 0],[1, 1]),([1, 1, 0, 1],[1, 1, 0, 1]),([1, 1, 1, 0],[1, 1, 1]),([1, 1, 1, 1],[1, 1, 1, 1]),([0, 0, 0, 0, 0],[]),([0, 0, 0, 0, 1],[1]),([0, 0, 0, 1, 0],[1]),([0, 0, 0, 1, 1],[1, 1]),([0, 0, 1, 0, 0],[1]),([0, 0, 1, 0, 1],[1, 0, 1]),([0, 0, 1, 1, 0],[1, 1]),([0, 0, 1, 1, 1],[1, 1, 1]),([0, 1, 0, 0, 0],[1]),([0, 1, 0, 0, 1],[1, 0, 1]),([0, 1, 0, 1, 0],[1, 0, 1]),([0, 1, 0, 1, 1],[1, 0, 1, 1]),([0, 1, 1, 0, 0],[1, 1]),([0, 1, 1, 0, 1],[1, 1, 0, 1]),([0, 1, 1, 1, 0],[1, 1, 1]),([0, 1, 1, 1, 1],[1, 1, 1, 1]),([1, 0, 0, 0, 0],[1]),([1, 0, 0, 0, 1],[1, 0, 1]),([1, 0, 0, 1, 0],[1, 0, 1]),([1, 0, 0, 1, 1],[1, 0, 1, 1]),([1, 0, 1, 0, 0],[1, 0, 1]),([1, 0, 1, 0, 1],[1, 0, 1, 0, 1]),([1, 0, 1, 1, 0],[1, 0, 1, 1]),([1, 0, 1, 1, 1],[1, 0, 1, 1, 1]),([1, 1, 0, 0, 0],[1, 1]),([1, 1, 0, 0, 1],[1, 1, 0, 1]),([1, 1, 0, 1, 0],[1, 1, 0, 1]),([1, 1, 0, 1, 1],[1, 1, 0, 1, 1]),([1, 1, 1, 0, 0],[1, 1, 1]),([1, 1, 1, 0, 1],[1, 1, 1, 0, 1]),([1, 1, 1, 1, 0],[1, 1, 1, 1]),([1, 1, 1, 1, 1],[1, 1, 1, 1, 1])]
def targetMachine : Machine 3 where
  start := 0
  initial := []
  final := fun _ => []
  step := fun q c => match q.val, c with
    | 0, 0 => (0, [])
    | 0, 1 => (1, [1])
    | 1, 0 => (2, [])
    | 1, 1 => (1, [1])
    | 2, 0 => (2, [])
    | 2, 1 => (1, [0, 1])
    | _, _ => (0, [])
theorem targetUpper : Fits targetMachine targetData := by
  have h : targetData.all (fun t => value targetMachine t.1 == t.2) = true := by decide +kernel
  intro t ht
  simpa using List.all_eq_true.mp h t ht
theorem targetLower (m : Machine n) (h : Fits m targetData) : 3 ≤ n := by
  have d01 : (atState m []).val ≠ (atState m [1]).val := by
    intro eq
    have bad := separate m [] [1] [0, 1] (Fin.ext eq)
    simp only [List.cons_append, List.nil_append] at bad
    have v0 : value m [0, 1] = [1] := h ([0, 1], [1]) (by decide +kernel)
    rw [v0] at bad
    have v1 : value m [1] = [1] := h ([1], [1]) (by decide +kernel)
    rw [v1] at bad
    have v2 : value m [1, 0, 1] = [1, 0, 1] := h ([1, 0, 1], [1, 0, 1]) (by decide +kernel)
    rw [v2] at bad
    have v3 : value m [] = [] := h ([], []) (by decide +kernel)
    rw [v3] at bad
    contradiction
  have d02 : (atState m []).val ≠ (atState m [1, 0]).val := by
    intro eq
    have bad := separate m [] [1, 0] [1] (Fin.ext eq)
    simp only [List.cons_append, List.nil_append] at bad
    have v0 : value m [1] = [1] := h ([1], [1]) (by decide +kernel)
    rw [v0] at bad
    have v1 : value m [1, 0] = [1] := h ([1, 0], [1]) (by decide +kernel)
    rw [v1] at bad
    have v2 : value m [1, 0, 1] = [1, 0, 1] := h ([1, 0, 1], [1, 0, 1]) (by decide +kernel)
    rw [v2] at bad
    have v3 : value m [] = [] := h ([], []) (by decide +kernel)
    rw [v3] at bad
    contradiction
  have d12 : (atState m [1]).val ≠ (atState m [1, 0]).val := by
    intro eq
    have bad := separate m [1] [1, 0] [1] (Fin.ext eq)
    simp only [List.cons_append, List.nil_append] at bad
    have v0 : value m [1, 1] = [1, 1] := h ([1, 1], [1, 1]) (by decide +kernel)
    rw [v0] at bad
    have v1 : value m [1, 0] = [1] := h ([1, 0], [1]) (by decide +kernel)
    rw [v1] at bad
    have v2 : value m [1, 0, 1] = [1, 0, 1] := h ([1, 0, 1], [1, 0, 1]) (by decide +kernel)
    rw [v2] at bad
    have v3 : value m [1] = [1] := h ([1], [1]) (by decide +kernel)
    rw [v3] at bad
    contradiction
  have lt0 := (atState m []).isLt
  have lt1 := (atState m [1]).isLt
  have lt2 := (atState m [1, 0]).isLt
  omega
#print axioms targetUpper
#print axioms targetLower
end Learned
