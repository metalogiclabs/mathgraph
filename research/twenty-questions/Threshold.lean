import Twelve
import Lower
namespace Threshold
open Intent Inquiry Locality Boundary
variable {n : Nat}
def edges (a b c : Fin n) : Edges n := [(a,b),(a,c),(b,c)].filter fun z => z.1 != z.2
theorem stable (a b c : Fin n) (l : List Nat) (f g : RowN n)
 (h : ∀ u ∈ edges a b c, f u.1 = f u.2 ↔ g u.1 = g u.2) :
 l.contains (key (f a) (f b) (f c)) = l.contains (key (g a) (g b) (g c)) := by
 have p (i j : Fin n) (m : (i,j) ∈ [(a,b),(a,c),(b,c)]) :
     f i = f j ↔ g i = g j := by
   by_cases e : i = j
   · simp [e]
   · exact h (i,j) (List.mem_filter.mpr ⟨m,by simp [e]⟩)
 simp only [key,p a b (by simp),p a c (by simp),p b c (by simp)]
def convert : Tree n → Plan n 3
 | .leaf u => .answer u
 | .ask a b c l s t =>
    .ask (edges a b c) (by unfold edges;exact List.length_filter_le _ _)
     (by intro z hz; simpa using (List.mem_filter.mp hz).2)
     (fun x => l.contains (key (x a) (x b) (x c))) (stable a b c l)
     (convert s) (convert t)
def Good (t : Tree n) := ∀ f g : RowN n, Inquiry.read f t = Inquiry.read g t → Agree f g
theorem cover (t : Tree n) (h : Good t) : tri n ≤ t.depth*3 := by
 have ht : height (convert t) = t.depth := by
   clear h
   induction t <;> simp_all only [convert,height,Tree.depth]
 have e (x : RowN n) : eval x (convert t) = Inquiry.read x t := by
   clear ht h
   induction t <;> simp_all only [convert,eval,Inquiry.read]
 rw [← ht]
 exact needed (convert t) (fun f g a => h f g (by rw [← e,← e];exact a))
theorem growth (d k : Nat) : ways (d+1) k ≤ (k+d+1)*ways d k := by
 induction d generalizing k with
 | zero => simp [ways]
 | succ d ih =>
   rw [ways]
   conv => rhs;rhs;rw [ways]
   rw [Nat.mul_add (k+d.succ+1)]
   apply Nat.add_le_add
   · rw [Nat.mul_left_comm (k+d.succ+1) k]
     apply Nat.mul_le_mul_left
     exact Nat.le_trans (ih k) (Nat.mul_le_mul_right _ (by omega))
   · simpa [Nat.add_assoc,Nat.add_left_comm,Nat.add_comm] using ih (k+1)
theorem exp (m : Nat) (h : 4 ≤ m) : 3*m+3 ≤ 2^m := by
 obtain ⟨r,rfl⟩ := Nat.exists_eq_add_of_le h
 clear h
 induction r with
 | zero => decide
 | succ m ih => rw [← Nat.add_assoc,Nat.pow_succ];omega
theorem gap (n : Nat) (h : 13 ≤ n) :
 ∃ d, ways n 0 ≤ 2^d ∧ d*3 < tri n := by
 obtain ⟨r,rfl⟩ := Nat.exists_eq_add_of_le h
 clear h
 induction r with
 | zero => exact ⟨25,by decide +kernel,by decide⟩
 | succ r ih =>
   let n := 13+r
   change ∃ d, ways (n+1) 0 ≤ 2^d ∧ d*3 < tri (n+1)
   have hn : 13 ≤ n := by unfold n;omega
   change ∃ d, ways n 0 ≤ 2^d ∧ d*3 < tri n at ih
   obtain ⟨d,a,b⟩ := ih
   refine ⟨n/3+d,?_,?_⟩
   · rw [Nat.pow_add]
     apply Nat.le_trans (growth n 0)
     apply Nat.mul_le_mul _ a
     have := exp (n/3) (by omega)
     omega
   · rw [tri];omega
def Loss (n : Nat) := ∃ d,
 (∃ bits : RowN n → Fin (2^d), ∀ f g, bits f = bits g → Agree f g) ∧
 ∀ t : Tree n, Good t → d < t.depth
theorem forever (n : Nat) (h : 10 ≤ n) : Loss n := by
 by_cases a : n = 10
 · subst n;exact ⟨17,compact 17 (by decide +kernel),Bound.lower Bound.ten⟩
 by_cases b : n = 11
 · subst n;exact ⟨20,compact 20 (by decide +kernel),Bound.lower Bound.eleven⟩
 by_cases c : n = 12
 · subst n
   refine ⟨23,Twelve.gap.1,?_⟩
   intro t ht
   apply Twelve.gap.2 t
   intro f g eq i j
   have cast (x : Twelve.X → Twelve.X) : Inquiry.read (fun i => (x i).val) t = Inquiry.read x t :=
     invariant _ _ (fun _ _ => ⟨fun e => Fin.ext e,fun e => congrArg Fin.val e⟩) t
   have r := ht (fun i => (f i).val) (fun i => (g i).val) (by rw [cast,cast,eq]) i j
   exact ⟨fun e => Fin.ext (r.mp (congrArg Fin.val e)),fun e => Fin.ext (r.mpr (congrArg Fin.val e))⟩
 obtain ⟨d,x,y⟩ := gap n (by omega)
 refine ⟨d,compact d x,?_⟩
 intro t ht
 have := cover t ht
 omega
#print axioms forever
end Threshold
