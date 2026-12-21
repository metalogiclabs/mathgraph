import Std
namespace Future
variable {A : Type}
abbrev W (A : Type) := List A
def basis (f : W A → Bool) :=
  ∃ reps : List (W A), ∀ w, ∃ v ∈ reps, ∀ z, f (w ++ z) = f (v ++ z)
-- A finite code for histories with a well-defined update and readout.
def coded (f : W A → Bool) :=
  ∃ (states : List (W A)) (code : W A → W A) (delta : W A → A → W A)
      (readout : W A → Bool), (∀ w, code w ∈ states) ∧
      (∀ w a, code (w ++ [a]) = delta (code w) a) ∧ (∀ w, f w = readout (code w))

theorem iff_finite (f : W A → Bool) : basis f ↔ coded f := by
  classical
  constructor
  · rintro ⟨reps,h⟩
    let R := fun w v : W A => v ∈ reps ∧ ∀ z, f (w ++ z) = f (v ++ z)
    let select := fun P : W A → Prop => if hp : ∃ x, P x then Classical.choose hp else []
    have good (w) : R w (select (R w)) := by
      have e : ∃ v, R w v := h w
      simp only [select,dite_eq_left e]
      exact Classical.choose_spec e
    refine ⟨reps,fun w => select (R w),fun v a => select (R (v ++ [a])), f,
      fun w => (good w).1, ?_, ?_⟩
    · intro w a
      apply congrArg select
      funext v
      apply propext
      simp only [R,List.append_assoc]
      apply and_congr_right
      intro _
      apply forall_congr'
      intro z
      rw [(good w).2 ([a] ++ z)]
    · intro w
      simpa using (good w).2 []
  · rintro ⟨states,c,d,o,mem,update,obs⟩
    have stable (z : W A) (x y : W A) (e : c x = c y) : f (x ++ z) = f (y ++ z) := by
      induction z generalizing x y with
      | nil => simp only [List.append_nil,obs,e]
      | cons a z ih =>
        have h := ih (x ++ [a]) (y ++ [a]) (by rw [update,update,e])
        simpa using h
    let rep := fun s => if h : ∃ w, c w = s then Classical.choose h else []
    refine ⟨states.map rep,fun w => ⟨rep (c w),List.mem_map.mpr ⟨c w,mem w,rfl⟩,fun z => stable z _ _ ?_⟩⟩
    have h : ∃ x, c x = c w := ⟨w,rfl⟩
    simp only [rep,dite_eq_left h]
    exact (Classical.choose_spec h).symm
#print axioms iff_finite
end Future
