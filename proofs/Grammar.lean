import Init
namespace Grammar
-- 0 = space, 1 = a, 2 = b. NFC, NFKC and casefold act as identity here.
abbrev W := List Nat
abbrev State := List W
def leftS (x : W) := x.dropWhile (· == 0)
def rightS (x : W) := (leftS x.reverse).reverse
def squash : W → W
  | [] => []
  | a :: xs => if a == 0 && xs.head? == some 0 then squash xs else a :: squash xs
def insertNat (x : Nat) : W → W
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: insertNat x ys
def sortW : W → W
  | [] => []
  | x :: xs => insertNat x (sortW xs)
def old : List (W → W) :=
  [id, leftS, rightS, fun x => leftS (rightS x),
   fun x => squash (leftS (rightS x)), fun x => x.filter (· != 0),
   sortW, id, id]
def start : State := [[1],[0,1],[1,0],[1,0,2],[1,0,0,2],[1,2]]
def fits : State → Bool
  | [a,b,c,d,e,f] => a != b && a == c && d == e && d != f
  | _ => false
def states : List State := [[[1],[0,1],[1,0],[1,0,2],[1,0,0,2],[1,2]],[[1],[1],[1,0],[1,0,2],[1,0,0,2],[1,2]],[[1],[0,1],[1],[1,0,2],[1,0,0,2],[1,2]],[[1],[1],[1],[1,0,2],[1,0,0,2],[1,2]],[[1],[1],[1],[1,0,2],[1,0,2],[1,2]],[[1],[1],[1],[1,2],[1,2],[1,2]],[[1],[0,1],[0,1],[0,1,2],[0,0,1,2],[1,2]],[[1],[1],[0,1],[0,1,2],[0,0,1,2],[1,2]],[[1],[0,1],[1],[0,1,2],[0,0,1,2],[1,2]],[[1],[1],[1],[0,1,2],[0,0,1,2],[1,2]],[[1],[1],[1],[0,1,2],[0,1,2],[1,2]]]
set_option maxRecDepth 8000
set_option maxHeartbeats 4000000
theorem closed : states.all (fun s => old.all (fun op => states.contains (s.map op))) = true := by
  decide +kernel
theorem impossible : states.all (fun s => !(fits s)) = true := by decide +kernel
inductive Reach (ops : List (W → W)) : State → Prop where
  | seed : Reach ops start
  | step {s : State} (f : W → W) : Reach ops s → f ∈ ops → Reach ops (s.map f)
theorem invariant {s : State} (h : Reach old s) : s ∈ states := by
  induction h with
  | seed => simp [states, start]
  | step f _ hf ih =>
    have t := List.all_eq_true.mp (List.all_eq_true.mp closed _ ih) f hf
    simpa using t
theorem no_old {s : State} (h : Reach old s) : fits s = false := by
  have t := List.all_eq_true.mp impossible s (invariant h)
  simpa using t
def extra (x : W) := squash (rightS x)
def works (ops : List (W → W)) : Prop :=
  ∃ s, Reach (ops ++ old) s ∧ fits s = true
theorem minimum : works [extra] ∧ ∀ ops, works ops → 1 ≤ ops.length := by
  constructor
  · exact ⟨start.map extra, Reach.step extra Reach.seed (by simp), by decide⟩
  · intro ops h
    cases ops with
    | nil =>
      obtain ⟨s, h, ok⟩ := h
      have bad : fits s = false := no_old h
      rw [bad] at ok
      contradiction
    | cons => simp
theorem fifth : extra [0,0,1] = extra [0,1] ∧ extra [0,1] ≠ extra [1] := by decide
#print axioms fifth
#print axioms minimum
#print axioms no_old
end Grammar
