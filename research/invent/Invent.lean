import Std
namespace Invent
structure Op where
  a : Int
  b : Int
  c : Int
  d : Int
  x : Int
  y : Int
  deriving DecidableEq, Repr

def applyOp (m : Op) (p : Int × Int) : Int × Int :=
  (m.a*p.1 + m.c*p.2 + m.x, m.b*p.1 + m.d*p.2 + m.y)
def mul (m n : Op) : Op :=
  ⟨m.a*n.a + m.c*n.b, m.b*n.a + m.d*n.b,
   m.a*n.c + m.c*n.d, m.b*n.c + m.d*n.d,
   m.a*n.x + m.c*n.y + m.x, m.b*n.x + m.d*n.y + m.y⟩

theorem composition (m n : Op) (p : Int × Int) :
    applyOp (mul m n) p = applyOp m (applyOp n p) := by
  simp only [applyOp,mul,Prod.mk.injEq]
  constructor <;> grind

variable {k : Nat}
abbrev Word (k : Nat) := List (Fin k)
def eval (f : Fin k → Op) : Word k → (Int × Int) → (Int × Int)
  | [], p => p
  | a::w, p => applyOp (f a) (eval f w p)

def ordered : Word k → Prop
  | [] => True
  | [_] => True
  | b::a::w => b ≤ a ∧ ordered (a::w)

def closed (f : Fin k → Op) := ∀ b a : Fin k, a < b →
  ∃ c d : Fin k, c < b ∧ mul (f b) (f a) = mul (f c) (f d)
instance (f : Fin k → Op) : Decidable (closed f) := by unfold closed; infer_instance

theorem normal (f : Fin k → Op) (h : closed f) (w : Word k) :
    ∃ v : Word k, ordered v ∧ v.length = w.length ∧ ∀ p, eval f w p = eval f v p := by
  have aux (n : Nat) (u : Word k) (le : u.length ≤ n) :
      ∃ v : Word k, ordered v ∧ v.length = u.length ∧ ∀ p, eval f u p = eval f v p := by
    induction n generalizing u with
    | zero =>
      have : u = [] := by simpa using le
      subst u
      exact ⟨[],trivial,rfl,fun _ => rfl⟩
    | succ n ih =>
      cases u with
      | nil => exact ⟨[],trivial,rfl,fun _ => rfl⟩
      | cons b tail =>
        induction b using WellFounded.induction (measure (fun x : Fin k => x.val)).wf generalizing tail with
        | h b smaller =>
          obtain ⟨v,hv,len,e⟩ := ih tail (by simpa using le)
          cases v with
          | nil =>
            refine ⟨[b],trivial,congrArg Nat.succ len,?_⟩
            intro p
            exact congrArg (applyOp (f b)) (e p)
          | cons a xs =>
            by_cases lt : a < b
            · obtain ⟨c,d,hc,law⟩ := h b a lt
              obtain ⟨u,hu,hlen,ee⟩ := smaller c hc (d::xs) (by
                simp only [List.length_cons] at len le ⊢
                omega)
              refine ⟨u,hu,by simp only [List.length_cons] at len hlen ⊢; omega,?_⟩
              intro p
              calc
                _ = applyOp (f b) (applyOp (f a) (eval f xs p)) := by rw [eval,e,eval]
                _ = eval f (c::d::xs) p := by rw [← composition,law,composition]; rfl
                _ = _ := ee p
            · refine ⟨b::a::xs,⟨by omega,hv⟩,congrArg Nat.succ len,?_⟩
              intro p
              exact congrArg (applyOp (f b)) (e p)
  exact aux w.length w (Nat.le_refl _)
#print axioms normal
end Invent

namespace Invent
def identityOp : Op := ⟨1,0,0,1,0,0⟩
def compileOps : List Op → Op
  | [] => identityOp
  | a::xs => mul a (compileOps xs)
theorem expands (ops : List Op) (p : Int × Int) :
    applyOp (compileOps ops) p = ops.foldr applyOp p := by
  induction ops with
  | nil => simp [compileOps,applyOp,identityOp]
  | cons a xs ih => rw [compileOps,composition,ih]; rfl

-- Local replacement is sound under any surrounding point transformations.
theorem contextual (before after : List Op) (b a c d : Op)
    (h : mul b a = mul c d) (p : Int × Int) :
    (before ++ [b,a] ++ after).foldr applyOp p =
    (before ++ [c,d] ++ after).foldr applyOp p := by
  simp only [List.foldr_append,List.foldr_cons,List.foldr_nil,← composition,h]
#print axioms contextual
end Invent
