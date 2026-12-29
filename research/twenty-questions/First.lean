import Threshold
import Packed
open Inquiry Packed
set_option maxRecDepth 100000
namespace Size3
def data := (include_str "3.ascii").toUTF8
def plan := tree (n:=3) (by decide) data 3 0
theorem depth : plan.depth ≤ 3 := height _ _ _ _
theorem ok : check (n:=3) (by decide) data 3 5 = true := by native_decide
theorem valid : results plan = List.range (worlds 3).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 3 → A) (g : Fin 3 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size3
namespace Size4
def data := (include_str "4.ascii").toUTF8
def plan := tree (n:=4) (by decide) data 4 0
theorem depth : plan.depth ≤ 4 := height _ _ _ _
theorem ok : check (n:=4) (by decide) data 4 15 = true := by native_decide
theorem valid : results plan = List.range (worlds 4).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 4 → A) (g : Fin 4 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size4
namespace Size5
def data := (include_str "5.ascii").toUTF8
def plan := tree (n:=5) (by decide) data 6 0
theorem depth : plan.depth ≤ 6 := height _ _ _ _
theorem ok : check (n:=5) (by decide) data 6 52 = true := by native_decide
theorem valid : results plan = List.range (worlds 5).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 5 → A) (g : Fin 5 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size5
namespace Size6
def data := (include_str "6.ascii").toUTF8
def plan := tree (n:=6) (by decide) data 8 0
theorem depth : plan.depth ≤ 8 := height _ _ _ _
theorem ok : check (n:=6) (by decide) data 8 203 = true := by native_decide
theorem valid : results plan = List.range (worlds 6).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 6 → A) (g : Fin 6 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size6
namespace Size7
def data := (include_str "7.ascii").toUTF8
def plan := tree (n:=7) (by decide) data 10 0
theorem depth : plan.depth ≤ 10 := height _ _ _ _
theorem ok : check (n:=7) (by decide) data 10 877 = true := by native_decide
theorem valid : results plan = List.range (worlds 7).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 7 → A) (g : Fin 7 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size7
namespace Size8
def data := (include_str "8.ascii").toUTF8
def plan := tree (n:=8) (by decide) data 13 0
theorem depth : plan.depth ≤ 13 := height _ _ _ _
theorem ok : check (n:=8) (by decide) data 13 4140 = true := by native_decide
theorem valid : results plan = List.range (worlds 8).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 8 → A) (g : Fin 8 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size8
namespace Size9
def data := (include_str "9.ascii").toUTF8
def plan := tree (n:=9) (by decide) data 15 0
theorem depth : plan.depth ≤ 15 := height _ _ _ _
theorem ok : check (n:=9) (by decide) data 15 21147 = true := by native_decide
theorem valid : results plan = List.range (worlds 9).length := (verified _ _ _ _ ok).2
theorem identify {A B : Type} [DecidableEq A] [DecidableEq B] (f : Fin 9 → A) (g : Fin 9 → B) :
    Inquiry.read f plan = Inquiry.read g plan ↔ Agree f g := recover plan valid f g
#print axioms identify
end Size9
namespace Threshold
theorem small {n d : Nat} (t : Tree n) (h : t.depth ≤ d)
 (v : results t = List.range (worlds n).length)
 (z : 2^(d-1) < Boundary.ways n 0) : ¬ Loss n := by
 rintro ⟨b,⟨f,a⟩,g⟩
 have o := g t (fun x y w => (recover t v x y).mp w)
 have l := lower t v b f a
 rw [Boundary.number] at l
 exact Nat.not_le.mpr z (Nat.le_trans l (Nat.pow_le_pow_right (by decide) (by omega)))
theorem first (n : Nat) : Loss n ↔ 10 ≤ n := by
 refine ⟨?_,forever n⟩
 intro h
 by_cases u : 10 ≤ n
 · exact u
 exfalso
 have e : n=0 ∨ n=1 ∨ n=2 ∨ n=3 ∨ n=4 ∨ n=5 ∨ n=6 ∨ n=7 ∨ n=8 ∨ n=9 := by omega
 rcases e with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl
 · obtain ⟨_,_,g⟩ := h
   exact Nat.not_lt_zero _ (g (.leaf 0) (by intro f y _ i;exact Fin.elim0 i))
 · obtain ⟨_,_,g⟩ := h
   apply Nat.not_lt_zero _ (g (.leaf 0) ?_)
   intro f y _ i j
   simp [show i=j from Fin.ext (by omega)]
 · exact small (n:=2) (d:=1) (.ask 0 1 1 [7] (.leaf 0) (.leaf 1)) (by decide) (by decide) (by decide) h
 · exact small _ Size3.depth Size3.valid (by decide +kernel) h
 · exact small _ Size4.depth Size4.valid (by decide +kernel) h
 · exact small _ Size5.depth Size5.valid (by decide +kernel) h
 · exact small _ Size6.depth Size6.valid (by decide +kernel) h
 · exact small _ Size7.depth Size7.valid (by decide +kernel) h
 · exact small _ Size8.depth Size8.valid (by decide +kernel) h
 · exact small _ Size9.depth Size9.valid (by decide +kernel) h
#print axioms first
end Threshold
