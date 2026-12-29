import Intent
import Partition
namespace Locality
open Intent Inquiry
variable {n r : Nat}
abbrev RowN (n : Nat) := Fin n → Nat
def discrete : RowN n := fun i => i.val

-- A binary predicate of at most tri r pair facts. This even allows the
-- pair facts to involve more than r items. Bounds apply to the larger model.
inductive Plan (n r : Nat) where
 | answer (i : Nat)
 | ask (edges : Edges n) (cost : edges.length ≤ tri r)
     (diff : No edges (@id (Fin n))) (test : RowN n → Bool)
     (sound : ∀ f g : RowN n, (∀ u ∈ edges, f u.1 = f u.2 ↔ g u.1 = g u.2) →
       test f = test g)
     (yes no : Plan n r)

def eval (f : RowN n) : Plan n r → Nat
 | .answer x => x
 | .ask _ _ _ q _ a b => if q f then eval f a else eval f b
def height : Plan n r → Nat
 | .answer _ => 0
 | .ask _ _ _ _ _ a b => max (height a) (height b) + 1

theorem record (p : Plan n r) :
    ∃ b : Edges n, No b id ∧ b.length ≤ height p * tri r ∧
      ∀ f : RowN n, No b f → eval f p = eval discrete p := by
  induction p with
  | answer => exact ⟨[],by simp [No],by simp,fun _ _ => rfl⟩
  | ask e he hn q h a b ia ib =>
    have step (t : Plan n r) (bound : height t ≤ max (height a) (height b))
        (v : ∃ l : Edges n, No l id ∧ l.length ≤ height t * tri r ∧
          ∀ f : RowN n, No l f → eval f t = eval discrete t) :
        ∃ l : Edges n, No l id ∧ l.length ≤ (max (height a) (height b)+1)*tri r ∧
          ∀ f : RowN n, No l f → q f = q discrete ∧ eval f t = eval discrete t := by
      obtain ⟨l,nl,s,ih⟩ := v
      refine ⟨e++l,?_,?_,?_⟩
      · intro u hu
        exact (List.mem_append.mp hu).elim (hn u) (nl u)
      · rw [List.length_append,Nat.add_mul,Nat.one_mul]
        have := Nat.mul_le_mul_right (tri r) bound
        omega
      · intro f neg
        refine ⟨h f discrete ?_, ih f (fun u hu => neg u (List.mem_append.mpr (Or.inr hu)))⟩
        intro u hu
        exact iff_of_false (neg u (List.mem_append.mpr (Or.inl hu)))
          (fun eq => hn u hu (Fin.ext eq))
    cases eq : q discrete with
    | true =>
      obtain ⟨l,nl,s,ok⟩ := step a (Nat.le_max_left _ _) ia
      refine ⟨l,nl,s,?_⟩
      intro f neg
      simp [eval,(ok f neg).1,eq,(ok f neg).2]
    | false =>
      obtain ⟨l,nl,s,ok⟩ := step b (Nat.le_max_right _ _) ib
      refine ⟨l,nl,s,?_⟩
      intro f neg
      simp [eval,(ok f neg).1,eq,(ok f neg).2]

theorem needed (p : Plan n r)
    (ok : ∀ f g, eval f p = eval g p → Agree f g) :
    tri n ≤ height p * tri r := by
  obtain ⟨b,nb,c,h⟩ := record p
  have e : Exact (id : Fin n → Fin n) [] b := by
    intro f _ neg i j
    have z := ok f discrete (h f neg) i j
    exact z.trans ⟨fun a => Fin.ext a,fun a => congrArg Fin.val a⟩
  have w := lower id id (fun i => rfl) [] b (by simp [Yes]) nb e
  simp only [Nat.sub_self,List.length_nil,Nat.zero_add] at w
  exact Nat.le_trans w c
#print axioms needed
end Locality
