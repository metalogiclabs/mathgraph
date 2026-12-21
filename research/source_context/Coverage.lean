import Language
open Source Language
namespace Coverage
def test (e : Expr) (xs : List Nat) : Bool :=
  (List.range (cut e + cycle e)).all fun i =>
    xs.contains i || xs.any (fun j => decide (observe e i = observe e j))
theorem complete (e : Expr) (xs : List Nat) (ok : test e xs = true) :
    determines e xs := by
  apply (Language.exact e xs).mpr
  intro n
  obtain ⟨i,hi,eq⟩ := Language.finite e n
  have t := List.all_eq_true.mp ok i hi
  rcases Bool.or_eq_true_iff.mp t with h | h
  · exact ⟨i,by simpa using h,eq⟩
  · obtain ⟨j,hj,he⟩ := List.any_eq_true.mp h
    exact ⟨j,hj,eq.trans (of_decide_eq_true he)⟩
end Coverage
