import Subject
import Contract

theorem requirementBridge : FrozenContract.PreservesEveryCounter Subject.transform := by
  simpa only [FrozenContract.PreservesEveryCounter, Nat.add_zero] using Subject.candidateGuarantee

#print axioms requirementBridge
