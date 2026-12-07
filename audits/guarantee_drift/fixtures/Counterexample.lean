import Subject
import Contract

theorem zeroCounterexample : Subject.transform 0 ≠ 0 := by decide

theorem sourceRequirementRefuted : ¬ FrozenContract.PreservesEveryCounter Subject.transform := by
  intro preserves
  exact zeroCounterexample (preserves 0)

#print axioms zeroCounterexample
#print axioms sourceRequirementRefuted
