import Child
namespace Child
open Synth
inductive Op where
  | put0 | put1 | remove | skip
open Op
def table : Op → Table
  | put0 => path0T
  | put1 => path1T
  | remove => path2T
  | skip => path3T
def number : Op → Nat
  | put0 => 0
  | put1 => 1
  | remove => 2
  | skip => 3

theorem single (a : Op) (w : W) (hw : Good w) :
    ∃ v, advance (table a) w = some v ∧ Good v ∧
    ∀ input, meaning v input = act (number a) (meaning w input) := by
  cases a
  · exact update _ _ _ _ 0 path0Ok (by decide) (by decide) (by decide) w hw
  · exact update _ _ _ _ 1 path1Ok (by decide) (by decide) (by decide) w hw
  · exact update _ _ _ _ 2 path2Ok (by decide) (by decide) (by decide) w hw
  · exact update _ _ _ _ 3 path3Ok (by decide) (by decide) (by decide) w hw

inductive Edit where
  | e0 | e1 | e2 | e3 | e4 | e5
open Edit
-- Frozen child wiring, right then left. Each side starts nearest the cursor.
def wiring : Edit → Op × Op
  | e0 => (put0,skip)
  | e1 => (skip,remove)
  | e2 => (skip,put0)
  | e3 => (remove,skip)
  | e4 => (put1,skip)
  | e5 => (skip,put1)
abbrev Pair := W × W
def edit : Edit → Pair → Pair
  | e0,(r,l) => (0::r,l)
  | e1,(r,l) => (r,l.tail)
  | e2,(r,l) => (r,0::l)
  | e3,(r,l) => (r.tail,l)
  | e4,(r,l) => (1::r,l)
  | e5,(r,l) => (r,1::l)

def decode (p input : Pair) := (meaning p.1 input.1,meaning p.2 input.2)
def program : List Edit → Option Pair
  | [] => some ([],[])
  | a::es => do
    let p ← program es
    let r ← advance (table (wiring a).1) p.1
    let l ← advance (table (wiring a).2) p.2
    pure (r,l)

theorem adequate (es : List Edit) :
    ∃ p, program es = some p ∧ Good p.1 ∧ Good p.2 ∧
      ∀ input, decode p input = es.foldr edit input := by
  induction es with
  | nil =>
    have he : Good [] := ⟨by simp,rfl⟩
    exact ⟨([],[]),rfl,he,he,fun _ => rfl⟩
  | cons a es ih =>
    obtain ⟨p,hp,hr,hl,prev⟩ := ih
    obtain ⟨r,er,gr,dr⟩ := single (wiring a).1 p.1 hr
    obtain ⟨l,el,gl,dl⟩ := single (wiring a).2 p.2 hl
    refine ⟨(r,l),?_,gr,gl,?_⟩
    · simp [program,hp,er,el]
    · intro input
      rw [List.foldr_cons,← prev]
      change (meaning r input.1,meaning l input.2) = _
      rw [dr,dl]
      cases a <;> rfl
#print axioms adequate
end Child
