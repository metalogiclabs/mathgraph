import Std
namespace Text
inductive Letter where
  | a | b | c
  deriving DecidableEq
open Letter
abbrev Op := Letter → List Letter
def x : Op | a => [a,c] | b => [b] | c => [c]
def y : Op | a => [a] | b => [b,c] | c => [c]
def swap : Op | a => [b] | b => [a] | c => [c]
def doOp (f : Op) (s : List Letter) := s.flatMap f
theorem liftLaw (f g : Op) (h : ∀ a, f a = g a) (s : List Letter) :
    doOp f s = doOp g s := by rw [funext h]
theorem invented (s : List Letter) : doOp swap (doOp x (doOp swap s)) = doOp y s := by
  simp only [doOp,List.flatMap_assoc]
  apply congrArg (List.flatMap · s)
  funext i
  cases i <;> rfl
theorem laws (s : List Letter) :
    doOp x (doOp y s) = doOp y (doOp x s) ∧
    doOp x (doOp swap s) = doOp swap (doOp y s) ∧
    doOp y (doOp swap s) = doOp swap (doOp x s) := by
  simp only [doOp,List.flatMap_assoc]
  refine ⟨?_,?_,?_⟩ <;> apply congrArg (List.flatMap · s) <;> funext i <;> cases i <;> rfl
#print axioms invented
#print axioms laws
end Text
