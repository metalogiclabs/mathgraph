-- SysV x86-64 straight-line register fragment. Inputs are 32-bit EDI and ESI.
-- Model only the low 32-bit result of a normal call. No memory or flag inputs.
import Std
namespace Native
abbrev Bytes := List Nat
abbrev Word := List Bool
def low (v : Nat) := v % 4294967296

def body (x bit : Nat) : Bytes → Option Nat
  | [195] => some x
  | 1 :: 240 :: rest => body (low (x + bit)) bit rest
  | 49 :: 240 :: rest => body (x ^^^ bit) bit rest
  | 107 :: 192 :: k :: rest => if k < 128 then body (low (x*k)) bit rest else none
  | 131 :: 192 :: k :: rest => if k < 128 then body (low (x+k)) bit rest else none
  | 131 :: 224 :: k :: rest => if k < 128 then body (x &&& k) bit rest else none
  | 131 :: 240 :: k :: rest => if k < 128 then body (x ^^^ k) bit rest else none
  | 209 :: 232 :: rest => body (x >>> 1) bit rest
  | 193 :: 232 :: k :: rest => if k < 32 then body (x >>> k) bit rest else none
  | _ => none

def call (code : Bytes) (s : Nat) (a : Bool) : Option Nat :=
  match code with
  | 137 :: 248 :: tail => body (low s) (if a then 1 else 0) tail
  | _ => none

structure Image where
  step : Bytes
  readout : Bytes

structure Model where
  edges : List (Nat × Nat)
  labels : List Bool

def Model.go (m : Model) (i : Nat) (a : Bool) :=
  let p := m.edges[i]?.getD (0,0)
  if a then p.2 else p.1

def Model.out (m : Model) (i : Nat) := m.labels[i]?.getD false

def trace (p : Image) (s : Nat) : Word → Option Nat
  | [] => some s
  | a :: w => (call p.step s a).bind fun t => trace p t w

def observe (p : Image) (x : Option Nat) :=
  x.bind fun s => (call p.readout s false).map fun b => b != 0

abbrev Link := List (Nat × Nat)

def nextOK (p : Image) (m : Model) (r : Link) (x : Nat × Nat) (a : Bool) : Bool :=
  match call p.step x.1 a with
  | none => false
  | some s => decide ((s,m.go x.2 a) ∈ r)

def check (p : Image) (m : Model) (r : Link) : Bool :=
  decide ((0,0) ∈ r) && r.all fun x =>
    decide (observe p (some x.1) = some (m.out x.2)) &&
    (nextOK p m r x false && nextOK p m r x true)

theorem simulate (p : Image) (m : Model) (r : Link) (ok : check p m r = true) (w : Word) :
    ∃ s, trace p 0 w = some s ∧ (s,w.foldl m.go 0) ∈ r ∧
      observe p (trace p 0 w) = some (m.out (w.foldl m.go 0)) := by
  unfold check at ok
  obtain ⟨root,all⟩ := Bool.and_eq_true_iff.mp ok
  suffices H : ∀ x i, (x,i) ∈ r → ∃ s, trace p x w = some s ∧ (s,w.foldl m.go i) ∈ r ∧
      observe p (trace p x w) = some (m.out (w.foldl m.go i)) from
    H 0 0 (of_decide_eq_true root)
  induction w with
  | nil =>
    intro x i h
    have u := (List.all_eq_true.mp all) (x,i) h
    exact ⟨x,rfl,h,of_decide_eq_true (Bool.and_eq_true_iff.mp u).1⟩
  | cons a w ih =>
    intro x i h
    have u := (List.all_eq_true.mp all) (x,i) h
    have b := Bool.and_eq_true_iff.mp (Bool.and_eq_true_iff.mp u).2
    have v : nextOK p m r (x,i) a = true := by cases a; exact b.1; exact b.2
    unfold nextOK at v
    cases e : call p.step x a with
    | none => simp [e] at v
    | some y =>
      have mem : (y,m.go i a) ∈ r := by simpa [e] using v
      simp only [trace,e,List.foldl_cons]
      exact ih y _ mem

theorem universal (p : Image) (m : Model) (r : Link) (ok : check p m r = true) (w : Word) :
    observe p (trace p 0 w) = some (m.out (w.foldl m.go 0)) :=
  (simulate p m r ok w).choose_spec.2.2

theorem bounded (p : Image) (m : Model) (r : Link) (ok : check p m r = true) (w : Word) :
    ∃ s ∈ r.map Prod.fst, trace p 0 w = some s := by
  obtain ⟨s,e,h,_⟩ := simulate p m r ok w
  exact ⟨s,List.mem_map.mpr ⟨_,h,rfl⟩,e⟩
#print axioms bounded
#print axioms universal
end Native
