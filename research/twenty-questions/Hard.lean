import Cert
namespace Bound
open Inquiry
variable {n d i j k : Nat} {e b : E} {p x : C}
def Solves (e : E) (w : Fin n → Nat) (t : Tree n) :=
 ∀ x y : C, OK e x → OK e y → Inquiry.read (x ∘ w) t = Inquiry.read (y ∘ w) t → Agree n x y
def Hard (n : Nat) (e : E) (d : Nat) :=
 ∀ t : Tree n, t.depth ≤ d → ∀ w : Fin n → Nat, (∀ i, w i < n) → Solves e w t → False
def policy (w : Fin n → Nat) : Tree n → Strategy C
 | .leaf u => .stop u
 | .ask a r c l s t => .ask (fun x => l.contains (key (x (w a)) (x (w r)) (x (w c))))
    (policy w s) (policy w t)
theorem obstruct {g : Graph} (ok : safe g) (too : 2^d < g.size) : Hard g.n g.edges d := by
 intro t h w _ sol
 have dp : depth (policy w t) = t.depth := by
   clear sol h
   induction t <;> simp_all only [policy,depth,Tree.depth]
 have eq (x : C) : run x (policy w t) = Inquiry.read (x ∘ w) t := by
   clear sol h dp
   induction t <;> simp_all only [policy,run,Inquiry.read,Function.comp_apply]
 obtain ⟨bits,hs⟩ := encode (policy w t) d (dp ▸ h)
 obtain ⟨f,o,inj⟩ := ok
 apply Nat.not_le.mpr too
 apply Auto.bound (fun i => bits (f i))
 intro i j he
 exact inj i j (sol _ _ (o i) (o j) (by rw [← eq,← eq];exact hs _ _ he))
def sep (b : E) (p : C) (i j : Nat) := i ≠ j → link b (p i) (p j)
instance (b : E) (p : C) (i j : Nat) : Decidable (sep b p i j) := by unfold sep;infer_instance
def Route (n : Nat) (e : E) (d i j k : Nat) :=
 ∃ b p, Hard n b d ∧ Move n e n b p ∧ (∀ a < n, p a < n) ∧
   sep b p i j ∧ sep b p i k ∧ sep b p j k
theorem separated (u : OK b x) (v : sep b p i j) : x (p i) = x (p j) ↔ i = j := by
 constructor
 · intro h
   apply Classical.byContradiction
   intro hne
   exact pull u (v hne) h
 · exact fun h => by rw [h]
theorem step (pos : 0 < n) (all : ∀ i < n, ∀ j < n, ∀ k < n, Route n e d i j k) :
    Hard n e (d+1) := by
 intro t ht w hw sol
 cases t with
 | leaf u =>
   obtain ⟨b,p,h,m,hp,_⟩ := all 0 pos 0 pos 0 pos
   apply h (.leaf u) (Nat.zero_le _) (p ∘ w) (fun a => hp _ (hw a))
   intro x y hx hy _
   exact m.back (sol _ _ (m.valid hx) (m.valid hy) rfl)
 | ask a r c l s t =>
   obtain ⟨b,p,h,m,hp,v,z,u⟩ := all _ (hw a) _ (hw r) _ (hw c)
   let next := if l.contains (key (w a) (w r) (w c)) then s else t
   have hn : next.depth ≤ d := by
     have L := Nat.max_le.mp (Nat.le_of_succ_le_succ (show max s.depth t.depth + 1 ≤ d+1 from ht))
     unfold next
     split
     · exact L.1
     · exact L.2
   have same (x : C) (hx : OK b x) :
      Inquiry.read ((x ∘ p) ∘ w) (.ask a r c l s t) = Inquiry.read (x ∘ (p ∘ w)) next := by
     simp only [Inquiry.read,Function.comp_apply,key,separated hx v,separated hx z,separated hx u,next]
     rw [apply_ite (Inquiry.read (x ∘ (p ∘ w)))]
     rfl
   apply h next hn (p ∘ w) (fun a => hp _ (hw a))
   intro x y hx hy he
   apply m.back
   exact sol _ _ (m.valid hx) (m.valid hy) (by rw [same x hx,same y hy];exact he)
theorem lower (h : Hard n [] d) (t : Tree n)
 (s : ∀ x y : Fin n → Nat, Inquiry.read x t = Inquiry.read y t → Inquiry.Agree x y) :
 d < t.depth := by
 apply Nat.lt_of_not_ge
 intro le
 apply h t le Fin.val Fin.isLt
 intro x y _ _ he i hi j hj
 exact s _ _ he ⟨i,hi⟩ ⟨j,hj⟩
end Bound
