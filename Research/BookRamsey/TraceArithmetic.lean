import Std

/-!
Conditional arithmetic endpoints only. These declarations do NOT prove that
every book-free graph supplies the trace premises. That producer bridge is
explicitly outside this file's verification boundary.
-/
namespace BookRamsey

theorem degree14_conflict (neighborSum nonneighborSum : Int)
    (hA : 238 ≤ neighborSum) (hB : nonneighborSum ≤ 378)
    (hLocal : neighborSum - nonneighborSum ≤ -144) : False := by
  omega

theorem regular_trace5_forced (t2 t3 t4 t5 : Int)
    (h2 : t2 = 666)
    (h3 : t3 = -5 * t2 + 7326)
    (h4 : t4 = 7 * t2 - 5 * t3 + 131868)
    (h5 : t5 = 7 * t3 - 5 * t4 + 2373624) : t5 = 1818846 := by
  omega

theorem regular_trace5_conflict (t2 t3 t4 t5 : Int)
    (h2 : t2 = 666)
    (h3 : t3 = -5 * t2 + 7326)
    (h4 : t4 = 7 * t2 - 5 * t3 + 131868)
    (h5 : t5 = 7 * t3 - 5 * t4 + 2373624)
    (hClosedWalk : t5 % 5 = 0) : False := by
  have h := regular_trace5_forced t2 t3 t4 t5 h2 h3 h4 h5
  omega

#print axioms degree14_conflict
#print axioms regular_trace5_forced
#print axioms regular_trace5_conflict
end BookRamsey
