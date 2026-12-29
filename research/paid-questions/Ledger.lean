import Language
open Language
namespace Ledger
-- Reconstruct the billed work independently of the JavaScript counters.
-- The pair ordering matters for breaking ties between minimax trees.
def ordered : List Q := (List.range 4).flatMap fun i =>
  (List.range 4).filterMap fun j =>
    if i < j then some (mask (fun v => v[i]! == v[j]!),0) else none

abbrev Score := Nat × Nat -- worst cost and total replay nodes across the support
abbrev Memo := Std.HashMap Nat Score
def count (s : Nat) := (worlds.filter (fun i => s.testBit i)).length

-- Each genuine split removes at least one world on both branches.
-- Fuel 15 suffices here. A sentinel cost exceeds every valid depth-14 tree.
def scan (qs : List Q) : Nat → Nat → StateM Memo Score
| 0, _ => pure (999,0)
| k+1, s => do
  if (s &&& (s-1)) == 0 then return (0,1)
  let cache ← get
  if let some x := cache[s]? then return x
  let mut best : Score := (999,0)
  for q in qs do
    let a := s &&& q.1
    if a != 0 && a != s then
      let x ← scan qs k a
      let y ← scan qs k (s-a)
      let c := fee q + max x.1 y.1
      if c < best.1 then best := (c,count s + x.2 + y.2)
  modify fun m => m.insert s best
  return best

def bill (c : Nat) : Nat × Nat :=
  let qs := ordered ++ added c
  let (score,memo) := (scan qs 15 32767).run {}
  let cells := worlds.length * (added c).length
  (cells + qs.length * memo.size,cells + score.2)
def total := (List.range 15).foldl (fun acc i =>
  let b := bill (i+1)
  (acc.1+b.1,acc.2+b.2)) ((0,0) : Nat × Nat)

theorem charges : total = (217500,6553) := by native_decide
theorem paidFrontier (r t : Nat) : Paid total.1 total.2 r t ↔
    min (r*60) (224053+r*42) ≤ t := by
  rw [charges]
  exact optimal 217500 6553 r t
theorem strictlyBetter (r : Nat) :
    total.1 + total.2 + r*42 < r*60 ↔ 12448 ≤ r := by
  rw [charges]
  exact breakEven r
#print axioms charges
#print axioms paidFrontier
#print axioms strictlyBetter
end Ledger
