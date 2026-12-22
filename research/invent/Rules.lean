import Invent
open Invent
set_option maxHeartbeats 16000000
set_option maxRecDepth 8000
def fontTools (i : Fin 5) : Op := [⟨1,0,0,1,2,1⟩,⟨1,0,0,1,-1,2⟩,⟨1,0,0,1,-2,-1⟩,⟨1,0,0,1,1,-2⟩,⟨0,1,-1,0,0,0⟩].getD i.val identityOp
theorem fontToolsOp0 : fontTools 0 = compileOps [⟨1,0,0,1,2,1⟩] := by decide +kernel
theorem fontToolsOp1 : fontTools 1 = compileOps [⟨0,1,-1,0,0,0⟩,⟨1,0,0,1,2,1⟩,⟨0,1,-1,0,0,0⟩,⟨0,1,-1,0,0,0⟩,⟨0,1,-1,0,0,0⟩] := by decide +kernel
theorem fontToolsOp2 : fontTools 2 = compileOps [⟨0,1,-1,0,0,0⟩,⟨0,1,-1,0,0,0⟩,⟨1,0,0,1,2,1⟩,⟨0,1,-1,0,0,0⟩,⟨0,1,-1,0,0,0⟩] := by decide +kernel
theorem fontToolsOp3 : fontTools 3 = compileOps [⟨0,1,-1,0,0,0⟩,⟨0,1,-1,0,0,0⟩,⟨0,1,-1,0,0,0⟩,⟨1,0,0,1,2,1⟩,⟨0,1,-1,0,0,0⟩] := by decide +kernel
theorem fontToolsOp4 : fontTools 4 = compileOps [⟨0,1,-1,0,0,0⟩] := by decide +kernel
theorem fontToolsRule1_0 : (0 : Nat) < 1 ∧ mul (fontTools 1) (fontTools 0) = mul (fontTools 0) (fontTools 1) := by decide +kernel
theorem fontToolsRule2_0 : (0 : Nat) < 2 ∧ mul (fontTools 2) (fontTools 0) = mul (fontTools 0) (fontTools 2) := by decide +kernel
theorem fontToolsRule2_1 : (1 : Nat) < 2 ∧ mul (fontTools 2) (fontTools 1) = mul (fontTools 1) (fontTools 2) := by decide +kernel
theorem fontToolsRule3_0 : (0 : Nat) < 3 ∧ mul (fontTools 3) (fontTools 0) = mul (fontTools 0) (fontTools 3) := by decide +kernel
theorem fontToolsRule3_1 : (1 : Nat) < 3 ∧ mul (fontTools 3) (fontTools 1) = mul (fontTools 1) (fontTools 3) := by decide +kernel
theorem fontToolsRule3_2 : (2 : Nat) < 3 ∧ mul (fontTools 3) (fontTools 2) = mul (fontTools 2) (fontTools 3) := by decide +kernel
theorem fontToolsRule4_0 : (1 : Nat) < 4 ∧ mul (fontTools 4) (fontTools 0) = mul (fontTools 1) (fontTools 4) := by decide +kernel
theorem fontToolsRule4_1 : (2 : Nat) < 4 ∧ mul (fontTools 4) (fontTools 1) = mul (fontTools 2) (fontTools 4) := by decide +kernel
theorem fontToolsRule4_2 : (3 : Nat) < 4 ∧ mul (fontTools 4) (fontTools 2) = mul (fontTools 3) (fontTools 4) := by decide +kernel
theorem fontToolsRule4_3 : (0 : Nat) < 4 ∧ mul (fontTools 4) (fontTools 3) = mul (fontTools 0) (fontTools 4) := by decide +kernel
theorem fontToolsClosed : closed fontTools := by decide +kernel
theorem fontToolsAll (w : Word 5) : ∃ v, ordered v ∧ v.length = w.length ∧ ∀ p, eval fontTools w p = eval fontTools v p := normal _ fontToolsClosed w
#print axioms fontToolsAll
def matplotlib (i : Fin 7) : Op := [⟨1,0,0,1,3,-2⟩,⟨1,0,0,1,-3,2⟩,⟨-1,0,0,-1,0,-4⟩,⟨1,0,0,1,3,2⟩,⟨-1,0,0,-1,0,0⟩,⟨1,0,0,-1,0,0⟩,⟨-1,0,0,1,3,2⟩].getD i.val identityOp
theorem matplotlibOp0 : matplotlib 0 = compileOps [⟨1,0,0,1,3,-2⟩] := by decide +kernel
theorem matplotlibOp1 : matplotlib 1 = compileOps [⟨-1,0,0,-1,0,0⟩,⟨1,0,0,1,3,-2⟩,⟨-1,0,0,-1,0,0⟩] := by decide +kernel
theorem matplotlibOp2 : matplotlib 2 = compileOps [⟨1,0,0,1,3,-2⟩,⟨1,0,0,-1,0,0⟩,⟨-1,0,0,-1,0,0⟩,⟨1,0,0,1,3,-2⟩,⟨1,0,0,-1,0,0⟩] := by decide +kernel
theorem matplotlibOp3 : matplotlib 3 = compileOps [⟨1,0,0,-1,0,0⟩,⟨1,0,0,1,3,-2⟩,⟨1,0,0,-1,0,0⟩] := by decide +kernel
theorem matplotlibOp4 : matplotlib 4 = compileOps [⟨-1,0,0,-1,0,0⟩] := by decide +kernel
theorem matplotlibOp5 : matplotlib 5 = compileOps [⟨1,0,0,-1,0,0⟩] := by decide +kernel
theorem matplotlibOp6 : matplotlib 6 = compileOps [⟨1,0,0,-1,0,0⟩,⟨1,0,0,1,3,-2⟩,⟨-1,0,0,-1,0,0⟩] := by decide +kernel
theorem matplotlibRule1_0 : (0 : Nat) < 1 ∧ mul (matplotlib 1) (matplotlib 0) = mul (matplotlib 0) (matplotlib 1) := by decide +kernel
theorem matplotlibRule2_0 : (1 : Nat) < 2 ∧ mul (matplotlib 2) (matplotlib 0) = mul (matplotlib 1) (matplotlib 2) := by decide +kernel
theorem matplotlibRule2_1 : (0 : Nat) < 2 ∧ mul (matplotlib 2) (matplotlib 1) = mul (matplotlib 0) (matplotlib 2) := by decide +kernel
theorem matplotlibRule3_0 : (0 : Nat) < 3 ∧ mul (matplotlib 3) (matplotlib 0) = mul (matplotlib 0) (matplotlib 3) := by decide +kernel
theorem matplotlibRule3_1 : (1 : Nat) < 3 ∧ mul (matplotlib 3) (matplotlib 1) = mul (matplotlib 1) (matplotlib 3) := by decide +kernel
theorem matplotlibRule3_2 : (0 : Nat) < 3 ∧ mul (matplotlib 3) (matplotlib 2) = mul (matplotlib 0) (matplotlib 4) := by decide +kernel
theorem matplotlibRule4_0 : (1 : Nat) < 4 ∧ mul (matplotlib 4) (matplotlib 0) = mul (matplotlib 1) (matplotlib 4) := by decide +kernel
theorem matplotlibRule4_1 : (0 : Nat) < 4 ∧ mul (matplotlib 4) (matplotlib 1) = mul (matplotlib 0) (matplotlib 4) := by decide +kernel
theorem matplotlibRule4_2 : (1 : Nat) < 4 ∧ mul (matplotlib 4) (matplotlib 2) = mul (matplotlib 1) (matplotlib 3) := by decide +kernel
theorem matplotlibRule4_3 : (1 : Nat) < 4 ∧ mul (matplotlib 4) (matplotlib 3) = mul (matplotlib 1) (matplotlib 2) := by decide +kernel
theorem matplotlibRule5_0 : (3 : Nat) < 5 ∧ mul (matplotlib 5) (matplotlib 0) = mul (matplotlib 3) (matplotlib 5) := by decide +kernel
theorem matplotlibRule5_1 : (4 : Nat) < 5 ∧ mul (matplotlib 5) (matplotlib 1) = mul (matplotlib 4) (matplotlib 6) := by decide +kernel
theorem matplotlibRule5_2 : (1 : Nat) < 5 ∧ mul (matplotlib 5) (matplotlib 2) = mul (matplotlib 1) (matplotlib 6) := by decide +kernel
theorem matplotlibRule5_3 : (0 : Nat) < 5 ∧ mul (matplotlib 5) (matplotlib 3) = mul (matplotlib 0) (matplotlib 5) := by decide +kernel
theorem matplotlibRule5_4 : (4 : Nat) < 5 ∧ mul (matplotlib 5) (matplotlib 4) = mul (matplotlib 4) (matplotlib 5) := by decide +kernel
theorem matplotlibRule6_0 : (4 : Nat) < 6 ∧ mul (matplotlib 6) (matplotlib 0) = mul (matplotlib 4) (matplotlib 5) := by decide +kernel
theorem matplotlibRule6_1 : (3 : Nat) < 6 ∧ mul (matplotlib 6) (matplotlib 1) = mul (matplotlib 3) (matplotlib 6) := by decide +kernel
theorem matplotlibRule6_2 : (0 : Nat) < 6 ∧ mul (matplotlib 6) (matplotlib 2) = mul (matplotlib 0) (matplotlib 5) := by decide +kernel
theorem matplotlibRule6_3 : (1 : Nat) < 6 ∧ mul (matplotlib 6) (matplotlib 3) = mul (matplotlib 1) (matplotlib 6) := by decide +kernel
theorem matplotlibRule6_4 : (3 : Nat) < 6 ∧ mul (matplotlib 6) (matplotlib 4) = mul (matplotlib 3) (matplotlib 5) := by decide +kernel
theorem matplotlibRule6_5 : (3 : Nat) < 6 ∧ mul (matplotlib 6) (matplotlib 5) = mul (matplotlib 3) (matplotlib 4) := by decide +kernel
theorem matplotlibClosed : closed matplotlib := by decide +kernel
theorem matplotlibAll (w : Word 7) : ∃ v, ordered v ∧ v.length = w.length ∧ ∀ p, eval matplotlib w p = eval matplotlib v p := normal _ matplotlibClosed w
#print axioms matplotlibAll
def reportlab (i : Fin 3) : Op := [⟨1,0,0,1,1,0⟩,⟨1,0,0,1,0,1⟩,⟨0,1,1,0,0,0⟩].getD i.val identityOp
theorem reportlabOp0 : reportlab 0 = compileOps [⟨1,0,0,1,1,0⟩] := by decide +kernel
theorem reportlabOp1 : reportlab 1 = compileOps [⟨0,1,1,0,0,0⟩,⟨1,0,0,1,1,0⟩,⟨0,1,1,0,0,0⟩] := by decide +kernel
theorem reportlabOp2 : reportlab 2 = compileOps [⟨0,1,1,0,0,0⟩] := by decide +kernel
theorem reportlabRule1_0 : (0 : Nat) < 1 ∧ mul (reportlab 1) (reportlab 0) = mul (reportlab 0) (reportlab 1) := by decide +kernel
theorem reportlabRule2_0 : (1 : Nat) < 2 ∧ mul (reportlab 2) (reportlab 0) = mul (reportlab 1) (reportlab 2) := by decide +kernel
theorem reportlabRule2_1 : (0 : Nat) < 2 ∧ mul (reportlab 2) (reportlab 1) = mul (reportlab 0) (reportlab 2) := by decide +kernel
theorem reportlabClosed : closed reportlab := by decide +kernel
theorem reportlabAll (w : Word 3) : ∃ v, ordered v ∧ v.length = w.length ∧ ∀ p, eval reportlab w p = eval reportlab v p := normal _ reportlabClosed w
#print axioms reportlabAll
