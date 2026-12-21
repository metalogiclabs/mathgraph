import Source
open Source
set_option maxRecDepth 16000
set_option maxHeartbeats 12000000

def r0 : Expr := (.node (fun x y z => if x = 0 then z else y) (.equal 0) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.equal 1) (.lit 1) (.node (fun x y z => if x = 0 then z else y) (.equal 2) (.lit 2) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 3) (.lit 0)) (.node (fun x y _ => if x ≤ y then 1 else 0) (.residue 99) (.lit 10) (.lit 0)) (.lit 0)) (.lit 3) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 11) (.lit 0)) (.lit 4) (.lit 5))))))
theorem r0_check : cut r0 = 3 ∧ cycle r0 = 100 ∧
    (List.range (3+100)).map (value r0) = [0,1,2,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,5,5,5] := by decide +kernel
#print axioms r0_check

def r1 : Expr := (.node (fun x _ _ => if x = 0 then 1 else 0) (.equal 1) (.lit 0) (.lit 0))
theorem r1_check : cut r1 = 2 ∧ cycle r1 = 1 ∧
    (List.range (2+1)).map (value r1) = [1,0,1] := by decide +kernel
#print axioms r1_check

def r2 : Expr := (.node (fun x _ _ => if x = 0 then 1 else 0) (.equal 1) (.lit 0) (.lit 0))
theorem r2_check : cut r2 = 2 ∧ cycle r2 = 1 ∧
    (List.range (2+1)).map (value r2) = [1,0,1] := by decide +kernel
#print axioms r2_check

def r3 : Expr := (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 9) (.lit 1) (.lit 0)) (.node (fun x y _ => if x ≠ y then 1 else 0) (.residue 99) (.lit 11) (.lit 0)) (.lit 0)) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 9) (.lit 2) (.lit 0)) (.node (fun x y _ => if x ≤ y then 1 else 0) (.residue 9) (.lit 4) (.lit 0)) (.lit 0)) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.node (fun x y _ => if x < y then 1 else 0) (.residue 99) (.lit 10) (.lit 0)) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 20) (.lit 0)) (.lit 0)) (.lit 0)) (.lit 1) (.lit 2)))
theorem r3_check : cut r3 = 0 ∧ cycle r3 = 100 ∧
    (List.range (0+100)).map (value r3) = [2,0,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2] := by decide +kernel
#print axioms r3_check

def r4 : Expr := (.node (fun x _ _ => if x = 0 then 1 else 0) (.equal 1) (.lit 0) (.lit 0))
theorem r4_check : cut r4 = 2 ∧ cycle r4 = 1 ∧
    (List.range (2+1)).map (value r4) = [1,0,1] := by decide +kernel
#print axioms r4_check

def r5 : Expr := (.node (fun x y z => if x = 0 then z else y) (.equal 1) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x _ _ => if x = 0 then 1 else 0) (.lessThan 2) (.lit 0) (.lit 0)) (.lessThan 5) (.lit 0)) (.lit 1) (.lit 2)))
theorem r5_check : cut r5 = 5 ∧ cycle r5 = 1 ∧
    (List.range (5+1)).map (value r5) = [2,0,1,1,1,2] := by decide +kernel
#print axioms r5_check

def r6 : Expr := (.lit 0)
theorem r6_check : cut r6 = 0 ∧ cycle r6 = 1 ∧
    (List.range (0+1)).map (value r6) = [0] := by decide +kernel
#print axioms r6_check

def r7 : Expr := (.node (fun x _ _ => if x = 0 then 1 else 0) (.lessThan 2) (.lit 0) (.lit 0))
theorem r7_check : cut r7 = 2 ∧ cycle r7 = 1 ∧
    (List.range (2+1)).map (value r7) = [0,0,1] := by decide +kernel
#print axioms r7_check

def r8 : Expr := (.node (fun x _ _ => if x = 0 then 1 else 0) (.lessThan 2) (.lit 0) (.lit 0))
theorem r8_check : cut r8 = 2 ∧ cycle r8 = 1 ∧
    (List.range (2+1)).map (value r8) = [0,0,1] := by decide +kernel
#print axioms r8_check

def r9 : Expr := (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 9) (.lit 1) (.lit 0)) (.node (fun x y _ => if x ≠ y then 1 else 0) (.residue 99) (.lit 11) (.lit 0)) (.lit 0)) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 9) (.lit 2) (.lit 0)) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.node (fun x y _ => if x < y then 1 else 0) (.residue 99) (.lit 10) (.lit 0)) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 20) (.lit 0)) (.lit 0)) (.lit 0)) (.lit 1) (.lit 2)))
theorem r9_check : cut r9 = 0 ∧ cycle r9 = 100 ∧
    (List.range (0+100)).map (value r9) = [2,0,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,2,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1,2,0,1,1,1,1,1,1,1,1] := by decide +kernel
#print axioms r9_check

def r10 : Expr := (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 9) (.lit 1) (.lit 0)) (.node (fun x y _ => if x ≠ y then 1 else 0) (.residue 99) (.lit 11) (.lit 0)) (.lit 0)) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x _ _ => if x = 0 then 1 else 0) (.equal 0) (.lit 0) (.lit 0)) (.lit 1) (.lit 2)))
theorem r10_check : cut r10 = 1 ∧ cycle r10 = 100 ∧
    (List.range (1+100)).map (value r10) = [2,0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,1,1,1,1,1,1,1] := by decide +kernel
#print axioms r10_check

def r11 : Expr := (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.equal 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 9) (.lit 1) (.lit 0)) (.lit 0)) (.lit 0) (.lit 1))
theorem r11_check : cut r11 = 2 ∧ cycle r11 = 10 ∧
    (List.range (2+10)).map (value r11) = [1,0,1,1,1,1,1,1,1,1,1,0] := by decide +kernel
#print axioms r11_check

def r12 : Expr := (.node (fun x y z => if x = 0 then z else y) (.equal 1) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 9) (.lit 2) (.lit 0)) (.node (fun x y _ => if x ≤ y then 1 else 0) (.residue 9) (.lit 4) (.lit 0)) (.lit 0)) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.node (fun x y _ => if x < y then 1 else 0) (.residue 99) (.lit 10) (.lit 0)) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 20) (.lit 0)) (.lit 0)) (.lit 0)) (.lit 1) (.lit 2)))
theorem r12_check : cut r12 = 2 ∧ cycle r12 = 100 ∧
    (List.range (2+100)).map (value r12) = [2,0,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2,1,1,1,2,2,2,2,2,2,2] := by decide +kernel
#print axioms r12_check

def r13 : Expr := (.node (fun x y z => if x = 0 then z else y) (.equal 1) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.equal 0) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x > y then 1 else 0) (.residue 99) (.lit 0) (.lit 0)) (.node (fun x y _ => if x < y then 1 else 0) (.residue 99) (.lit 20) (.lit 0)) (.lit 0)) (.lit 0)) (.lit 1) (.lit 2)))
theorem r13_check : cut r13 = 2 ∧ cycle r13 = 100 ∧
    (List.range (2+100)).map (value r13) = [1,0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1] := by decide +kernel
#print axioms r13_check

def r14 : Expr := (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 9) (.lit 1) (.lit 0)) (.node (fun x y _ => if x ≠ y then 1 else 0) (.residue 99) (.lit 11) (.lit 0)) (.lit 0)) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 9) (.lit 2) (.lit 0)) (.node (fun x y _ => if x ≤ y then 1 else 0) (.residue 9) (.lit 4) (.lit 0)) (.lit 0)) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.node (fun x y _ => if x < y then 1 else 0) (.residue 99) (.lit 10) (.lit 0)) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 20) (.lit 0)) (.lit 0)) (.lit 0)) (.lit 1) (.lit 2)))
theorem r14_check : cut r14 = 0 ∧ cycle r14 = 100 ∧
    (List.range (0+100)).map (value r14) = [2,0,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2] := by decide +kernel
#print axioms r14_check

def r15 : Expr := (.node (fun x y z => if x = 0 then z else y) (.equal 1) (.lit 1) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x _ _ => if x = 0 then 1 else 0) (.lessThan 2) (.lit 0) (.lit 0)) (.lessThan 5) (.lit 0)) (.lit 2) (.lit 0)))
theorem r15_check : cut r15 = 5 ∧ cycle r15 = 1 ∧
    (List.range (5+1)).map (value r15) = [0,1,2,2,2,0] := by decide +kernel
#print axioms r15_check

def r16 : Expr := (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = y then 1 else 0) (.residue 99) (.lit 1) (.lit 0)) (.lit 1) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = y then 1 else 0) (.residue 99) (.lit 2) (.lit 0)) (.lit 2) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 99) (.lit 3) (.lit 0)) (.node (fun x y _ => if x = y then 1 else 0) (.residue 99) (.lit 4) (.lit 0)) (.lit 0)) (.lit 3) (.lit 0))))
theorem r16_check : cut r16 = 0 ∧ cycle r16 = 100 ∧
    (List.range (0+100)).map (value r16) = [0,1,2,3,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0] := by decide +kernel
#print axioms r16_check

def r17 : Expr := (.node (fun x y z => if x = 0 then z else y) (.equal 1) (.lit 3) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = y then 1 else 0) (.residue 9) (.lit 1) (.lit 0)) (.node (fun x y _ => if x ≠ y then 1 else 0) (.residue 99) (.lit 11) (.lit 0)) (.lit 0)) (.lit 0) (.node (fun x y z => if x = 0 then z else y) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x = 0 then 0 else if y = 0 then 0 else 1) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 9) (.lit 2) (.lit 0)) (.node (fun x y _ => if x ≤ y then 1 else 0) (.residue 9) (.lit 4) (.lit 0)) (.lit 0)) (.node (fun x y _ => if x = 0 then (if y = 0 then 0 else 1) else 1) (.node (fun x y _ => if x < y then 1 else 0) (.residue 99) (.lit 10) (.lit 0)) (.node (fun x y _ => if x ≥ y then 1 else 0) (.residue 99) (.lit 20) (.lit 0)) (.lit 0)) (.lit 0)) (.lit 1) (.lit 2))))
theorem r17_check : cut r17 = 2 ∧ cycle r17 = 100 ∧
    (List.range (2+100)).map (value r17) = [2,3,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0,1,1,1,2,2,2,2,2,2,0] := by decide +kernel
#print axioms r17_check
