import Packed
open Inquiry Packed
set_option maxRecDepth 100000
namespace Size10
def data := (include_str "10.ascii").toUTF8
def plan := tree (n:=10) (by decide) data 18 0
theorem depth : plan.depth ≤ 18 := height _ _ _ _
theorem ok : check (n:=10) (by decide) data 18 115975 = true := by native_decide
theorem valid : results plan = List.range (worlds 10).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 10 → A) (g : Fin 10 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size10
