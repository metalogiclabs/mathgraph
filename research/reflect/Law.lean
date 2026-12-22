import Std
namespace Reflect
abbrev F := Rat → Rat
structure State where
  p : F
  b : F
def seed : State := ⟨fun _ => 0,fun _ => 1⟩
def teach (s : State) (x y : Rat) : State :=
  ⟨fun z => s.p z - s.b z * ((s.p x - y) / s.b x), fun z => s.b z * (z - x)⟩

theorem fits (s : State) (x y : Rat) (ok : s.b x ≠ 0) : (teach s x y).p x = y := by
  simp only [teach]
  rw [Rat.mul_comm, Rat.div_mul_cancel ok]
  grind

theorem retains (s : State) (x y z : Rat) (h : s.b z = 0) :
    (teach s x y).p z = s.p z := by
  simp only [teach,h,Rat.zero_mul]
  grind

theorem excluded (s : State) (x y z : Rat) :
    (teach s x y).b z = 0 ↔ s.b z = 0 ∨ z = x := by
  simp only [teach,Rat.mul_eq_zero]
  grind

-- Horner polynomials of at most n coefficients.
def poly : List Rat → F
  | [], _ => 0
  | a::as, z => a + z * poly as z

theorem diff (cs : List Rat) (x a : Rat) : ∃ ds : List Rat,
    ds.length = cs.length ∧ ∀ z, poly (a::cs) z = poly (a::cs) x + (z-x) * poly ds z := by
  induction cs generalizing a with
  | nil => exact ⟨[],rfl,fun z => by simp [poly]; grind⟩
  | cons b cs ih =>
    obtain ⟨ds,len,e⟩ := ih b
    refine ⟨poly (b::cs) x::ds,by simp [len],fun z => ?_⟩
    change a + z * poly (b::cs) z = a + x * poly (b::cs) x + (z-x) * (poly (b::cs) x + z * poly ds z)
    rw [e z]
    grind

theorem recover (s : State) (f : F) (cs : List Rat) (xs : List Rat)
    (size : cs.length = xs.length) (fresh : xs.Nodup)
    (ok : ∀ x ∈ xs, s.b x ≠ 0)
    (model : ∀ z, f z = s.p z - s.b z * poly cs z) :
    ∀ z, (xs.foldl (fun t x => teach t x (f x)) s).p z = f z := by
  induction xs generalizing s cs with
  | nil =>
    have e : cs = [] := by simpa using size
    subst cs
    intro z
    rw [model z]
    simp only [List.foldl_nil,poly,Rat.mul_zero]
    grind
  | cons x xs ih =>
    cases cs with
    | nil => simp at size
    | cons a cs =>
      obtain ⟨ds,len,eq⟩ := diff cs x a
      have nonzero := ok x (by simp)
      have c : (s.p x - f x) / s.b x = poly (a::cs) x := by
        have e : s.p x - f x = poly (a::cs) x * s.b x := by
          rw [model x]
          grind
        rw [e,Rat.mul_div_cancel nonzero]
      rw [List.foldl_cons]
      refine ih (teach s x (f x)) ds (len.trans (Nat.succ.inj size)) (List.nodup_cons.mp fresh).2 ?_ ?_
      · intro y hy h
        rcases (excluded _ _ _ _).mp h with h1|h2
        · exact ok y (by simp [hy]) h1
        · exact (List.nodup_cons.mp fresh).1 (h2 ▸ hy)
      · intro z
        rw [model z]
        simp only [teach,c]
        rw [eq z]
        grind
#print axioms fits
#print axioms retains
#print axioms recover
end Reflect

namespace Reflect
theorem negative (cs : List Rat) (z : Rat) :
    poly (cs.map (fun a => -a)) z = - poly cs z := by
  induction cs with
  | nil => simp only [List.map_nil,poly]; grind
  | cons a cs ih =>
    simp only [List.map_cons,poly,ih]
    grind

theorem fromSeed (cs xs : List Rat) (size : cs.length = xs.length) (h : xs.Nodup) :
    ∀ z, (xs.foldl (fun s x => teach s x (poly cs x)) seed).p z = poly cs z := by
  refine recover seed (poly cs) (cs.map fun a => -a) xs (by rw [List.length_map,size]) h ?_ ?_
  · intro x _
    exact (by decide : (1 : Rat) ≠ 0)
  · intro z
    rw [negative]
    change poly cs z = 0 - 1 * (-poly cs z)
    grind
#print axioms fromSeed
end Reflect
