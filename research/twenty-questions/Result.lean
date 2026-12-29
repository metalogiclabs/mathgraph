import First
import LocalLimit
import Law
import Ten
import Eleven
namespace Result
open Inquiry Threshold
def minimum (n d : Nat) :=
 (∃ t : Tree n, Good t ∧ t.depth = d) ∧ ∀ t : Tree n, Good t → d ≤ t.depth
theorem exactTen : minimum 10 18 := by
 have a : Good Size10.plan := fun f g h => (Size10.identify f g).mp h
 have l : ∀ t : Tree 10, Good t → 18 ≤ t.depth := Bound.lower Bound.ten
 exact ⟨⟨_,a,Nat.le_antisymm Size10.depth (l _ a)⟩,l⟩
theorem exactEleven : minimum 11 21 := by
 have a : Good Size11.plan := fun f g h => (Size11.identify f g).mp h
 have l : ∀ t : Tree 11, Good t → 21 ≤ t.depth := Bound.lower Bound.eleven
 exact ⟨⟨_,a,Nat.le_antisymm Size11.depth (l _ a)⟩,l⟩
def unrestricted (n d : Nat) :=
 (∃ bits : Locality.RowN n → Fin (2^d), ∀ f g, bits f = bits g → Agree f g) ∧
 ∀ b, (∃ bits : Locality.RowN n → Fin (2^b), ∀ f g, bits f = bits g → Agree f g) → d ≤ b
theorem info {n d : Nat} (t : Tree n) (ok : results t = List.range (worlds n).length)
 (a : Boundary.ways n 0 ≤ 2^d) (b : 2^(d-1) < Boundary.ways n 0) : unrestricted n d := by
 refine ⟨Boundary.compact _ a,?_⟩
 rintro k ⟨f,h⟩
 have u := lower t ok k f h
 rw [Boundary.number] at u
 apply Nat.le_of_not_gt
 intro g
 exact Nat.not_le.mpr b (Nat.le_trans u (Nat.pow_le_pow_right (by decide) (by omega)))
theorem infoTen : unrestricted 10 17 := info _ Size10.valid (by decide +kernel) (by decide +kernel)
theorem infoEleven : unrestricted 11 20 := info _ Size11.valid (by decide +kernel) (by decide +kernel)
abbrev Triple := Nat × Nat × Nat
def entries (q : Triple) := [q.1,q.2.1,q.2.2]
def covers (n d : Nat) (l : List Triple) :=
 decide (l.length ≤ d) && l.all (fun q => (entries q).all (fun i => i < n)) &&
 (List.range n).all fun i => (List.range n).all fun j =>
    i == j || l.any fun q => (entries q).contains i && (entries q).contains j
def ten : List Triple := [(5, 7, 8), (6, 7, 9), (1, 2, 5), (2, 6, 8), (3, 5, 6), (1, 4, 6), (4, 5, 9), (0, 1, 8), (1, 3, 7), (2, 3, 4), (0, 4, 7), (0, 4, 6), (2, 7, 9), (3, 4, 8), (0, 2, 5), (0, 3, 9), (1, 8, 9)]
def eleven : List Triple := [(4, 7, 8), (2, 8, 10), (0, 2, 3), (1, 5, 6), (1, 7, 10), (2, 4, 5), (1, 2, 9), (0, 1, 4), (3, 5, 10), (0, 9, 10), (4, 6, 10), (3, 4, 9), (1, 3, 8), (0, 6, 7), (0, 5, 8), (2, 3, 7), (5, 7, 9), (2, 3, 6), (6, 8, 9)]
theorem pairCoverage : covers 10 17 ten = true ∧ covers 11 19 eleven = true := by decide +kernel
#print axioms exactTen
#print axioms exactEleven
#print axioms infoTen
#print axioms infoEleven
#print axioms pairCoverage
#print axioms Threshold.first
#print axioms LocalLimit.unbounded
#print axioms Law.exactDepth
end Result
