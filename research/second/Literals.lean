import Direct
open Direct
def pathL : List (List Nat) := [[], [48], [49], [50]]
theorem pathNo (tr : List (List Nat)) (h : ∀ c ∈ tr, c ∈ pathL) : ¬ object tr.flatten := noObject pathL (by decide +kernel) tr h
#print axioms pathNo
def textL : List (List Nat) := [[], [48], [48, 50], [48, 51], [48, 52], [49], [50], [51], [52], [53], [53, 50], [53, 51], [53, 52]]
theorem textNo (tr : List (List Nat)) (h : ∀ c ∈ tr, c ∈ textL) : ¬ object tr.flatten := noObject textL (by decide +kernel) tr h
#print axioms textNo
