import Packed
open Inquiry Packed
set_option maxRecDepth 100000
namespace Size11
def data := (include_str "11.ascii").toUTF8
def plan := tree (n:=11) (by decide) data 21 0
theorem depth : plan.depth ≤ 21 := height _ _ _ _
theorem ok : check (n:=11) (by decide) data 21 678570 = true := by native_decide
theorem valid : results plan = List.range (worlds 11).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 11 → A) (g : Fin 11 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size11
