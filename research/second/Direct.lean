import Init
namespace Direct
-- Flatten each stored emission into its character codes. Any successful
-- interpreter run concatenates a finite sequence of those emissions.
def digits (s : List Nat) := s.all (fun c => decide (48 ≤ c ∧ c ≤ 57))
def object (s : List Nat) := ∃ pre rest, (∀ a ∈ pre, a < 48) ∧ s = pre ++ 123 :: rest
theorem noObject (literal : List (List Nat)) (h : literal.all digits = true)
    (trace : List (List Nat)) (ok : ∀ chunk ∈ trace, chunk ∈ literal) :
    ¬ object trace.flatten := by
  rintro ⟨pre,rest,_,he⟩
  have occurs : 123 ∈ trace.flatten := by rw [he]; simp
  obtain ⟨w,hw,inside⟩ := List.mem_flatten.mp occurs
  simp only [digits,List.all_eq_true,decide_eq_true_eq] at h
  have impossible := h w (ok w hw) 123 inside
  omega
#print axioms noObject
end Direct
