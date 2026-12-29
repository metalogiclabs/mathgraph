import Auto
namespace Intent
variable {n k : Nat}
abbrev Edges (n : Nat) := List (Fin n × Fin n)
def Yes {A : Type} (e : Edges n) (f : Fin n → A) :=
  ∀ z ∈ e, f z.1 = f z.2
def No {A : Type} (e : Edges n) (f : Fin n → A) :=
  ∀ z ∈ e, f z.1 ≠ f z.2
def Exact (p : Fin n → Fin k) (a b : Edges n) :=
  ∀ f : Fin n → Nat, Yes a f → No b f →
    ∀ i j, f i = f j ↔ p i = p j
-- Merge the ends of each equality. At most one additional name is lost.
theorem forest (p : Fin n → Fin k) (a : Edges n) (y : Yes a p) :
    ∃ (f : Fin n → Fin n) (lost : List (Fin n)),
    lost.length = a.length ∧ Yes a f ∧ (∀ i, p (f i) = p i) ∧
    ∀ i, i ∉ lost → f i = i := by
  induction a with
  | nil => exact ⟨id,[],rfl,by simp [Yes],fun _ => rfl,fun _ _ => rfl⟩
  | cons z t ih =>
    obtain ⟨f,l,hl,hy,hp,hfix⟩ := ih (fun x h => y x (List.mem_cons_of_mem _ h))
    let g (i : Fin n) := if f i = f z.1 then f z.2 else f i
    refine ⟨g,f z.1 :: l,by simp [hl],?_,?_,?_⟩
    · intro x h
      rcases List.mem_cons.mp h with rfl|hx
      · simp [g]
      · unfold g
        rw [hy x hx]
    · intro i
      unfold g
      split
      · rename_i e
        rw [hp, ← y z (by simp), ← hp z.1, ← e, hp]
      · exact hp i
    · intro i hi
      simp at hi
      simp [g,hfix i hi.2,hi.1]
theorem positive (p : Fin n → Fin k) (a b : Edges n)
    (y : Yes a p) (z : No b p) (e : Exact p a b) : n ≤ k + a.length := by
  classical
  obtain ⟨f,l,hl,hy,hp,hfix⟩ := forest p a y
  have h := e (fun i => (f i).val)
    (fun u hu => congrArg Fin.val (hy u hu))
    (fun u hu eq => z u hu (by rw [← hp u.1, ← hp u.2, Fin.ext eq]))
  let loc (i : Fin n) (v : i ∈ l) := Classical.choose (List.get_of_mem v)
  have spec (i : Fin n) (v : i ∈ l) : l.get (loc i v) = i := Classical.choose_spec (List.get_of_mem v)
  let code (i : Fin n) : Fin (k+l.length) :=
    if v : i ∈ l then Fin.natAdd k (loc i v) else Fin.castAdd l.length (p i)
  rw [←hl]
  apply Auto.bound code
  intro i j h0
  have m := congrArg Fin.val h0
  unfold code at m
  split at m <;> split at m <;> simp only [Fin.natAdd,Fin.castAdd,Fin.castLE] at m
  · rename_i vi vj
    have u : loc i vi = loc j vj := Fin.ext (by omega)
    exact (spec i vi).symm.trans ((congrArg l.get u).trans (spec j vj))
  · omega
  · omega
  · rename_i vi vj
    have w := (h i j).mpr (Fin.ext m)
    dsimp at w
    rw [hfix i vi,hfix j vj] at w
    exact Fin.ext w

def tri : Nat → Nat
  | 0 => 0
  | m+1 => tri m + m
theorem triangle (m : Nat) : 2 * tri m + m = m*m := by
  induction m with
  | zero => rfl
  | succ i ih => simp only [tri,Nat.succ_eq_add_one,Nat.add_mul,Nat.mul_add,Nat.one_mul,Nat.mul_one]; omega
theorem indexPairs (m : Nat) :
    ∃ f : Fin (tri m) → Nat × Nat,
      (∀ i, (f i).1 < (f i).2 ∧ (f i).2 < m) ∧ ∀ i j, f i = f j → i = j := by
  induction m with
  | zero => exact ⟨fun _ => (0,0),fun i => Fin.elim0 i,fun i => Fin.elim0 i⟩
  | succ m ih =>
    obtain ⟨g,ok,inj⟩ := ih
    let f (i : Fin (tri (m+1))) := if h : i.val < tri m then g ⟨i.val,h⟩ else (i.val-tri m,m)
    refine ⟨f,?_,?_⟩
    · intro i
      have b := i.isLt
      change i.val < tri m + m at b
      unfold f
      split
      · rename_i h
        exact ⟨(ok ⟨i.val,h⟩).1,Nat.lt_succ_of_lt (ok ⟨i.val,h⟩).2⟩
      · exact ⟨by dsimp;omega,Nat.lt_succ_self _⟩
    · intro i j e
      unfold f at e
      split at e <;> split at e
      · have h := congrArg Fin.val (inj _ _ e)
        exact Fin.ext h
      · rename_i h _
        have a := (ok ⟨i.val,h⟩).2
        rw [e] at a
        exact absurd a (Nat.lt_irrefl _)
      · rename_i _ h
        have a := (ok ⟨j.val,h⟩).2
        rw [←e] at a
        exact absurd a (Nat.lt_irrefl _)
      · simp at e; omega

def label (p : Fin n → Fin k) (u : Fin n × Fin n) :=
  (min (p u.1).val (p u.2).val,max (p u.1).val (p u.2).val)
theorem coverage (p : Fin n → Fin k) (rep : Fin k → Fin n) (onto : ∀ i, p (rep i) = i)
    (a b : Edges n) (y : Yes a p) (z : No b p) (e : Exact p a b)
    (i j : Nat) (lt : i < j) (hj : j < k) :
    ∃ u ∈ b, label p u = (i,j) := by
  let f (x : Fin n) := if (p x).val = i then j else (p x).val
  apply Classical.byContradiction
  intro miss
  have neg : No b f := by
    intro u hu he
    have ne : (p u.1).val ≠ (p u.2).val := fun h => z u hu (Fin.ext h)
    apply miss
    refine ⟨u,hu,?_⟩
    unfold f at he
    simp only [label,Prod.mk.injEq]
    split at he <;> split at he <;> omega
  have absurdEq := (e f (by intro u hu; unfold f;rw [y u hu]) neg
    (rep ⟨i,by omega⟩) (rep ⟨j,hj⟩)).mp (by simp [f,onto])
  rw [onto,onto] at absurdEq
  exact (Nat.ne_of_lt lt) (congrArg Fin.val absurdEq)

theorem lower (p : Fin n → Fin k) (rep : Fin k → Fin n) (onto : ∀ i, p (rep i) = i)
    (a b : Edges n) (y : Yes a p) (z : No b p) (e : Exact p a b) :
    n-k + tri k ≤ a.length+b.length := by
  obtain ⟨g,ok,inj⟩ := indexPairs k
  have hit (i : Fin (tri k)) : ∃ j : Fin b.length, label p (b.get j) = g i := by
    obtain ⟨u,hu,he⟩ := coverage p rep onto a b y z e _ _ (ok i).1 (ok i).2
    obtain ⟨j,rfl⟩ := List.get_of_mem hu
    exact ⟨j,he⟩
  have bound := Auto.bound (fun i => Classical.choose (hit i)) (by
    intro i j h
    apply inj
    exact (Classical.choose_spec (hit i)).symm.trans
      ((congrArg (fun r => label p (b.get r)) h).trans (Classical.choose_spec (hit j))))
  have pos := positive p a b y z e
  omega

-- A star in each class and one comparison between each two representatives.
theorem certify (p : Fin n → Fin k) (rep : Fin k → Fin n) (a b : Edges n)
    (onto : ∀ i, p (rep i) = i)
    (yes : ∀ u ∈ a, p u.1 = p u.2) (no : ∀ u ∈ b, p u.1 ≠ p u.2)
    (linked : ∀ i, rep (p i) = i ∨ (rep (p i),i) ∈ a)
    (apart : ∀ i j, i = j ∨ (rep i,rep j) ∈ b ∨ (rep j,rep i) ∈ b)
    (cost : a.length+b.length = n-k+tri k) :
    Yes a p ∧ No b p ∧ Exact p a b ∧ ∀ x y : Edges n, Yes x p → No y p → Exact p x y →
        a.length+b.length ≤ x.length+y.length := by
  refine ⟨yes,no,?_,by rw [cost];exact lower p rep onto⟩
  intro f yp zn i j
  have same (t : Fin n) : f (rep (p t)) = f t := by
    rcases linked t with h|h
    · rw [h]
    · exact yp _ h
  constructor
  · intro h
    have eq := (same i).trans (h.trans (same j).symm)
    rcases apart (p i) (p j) with u|u|u
    · exact u
    · exact False.elim (zn _ u eq)
    · exact False.elim (zn _ u eq.symm)
  · intro h
    rw [←same i, ←same j,h]
theorem silent {A : Type} (x y : A) (ne : x ≠ y) :
    ¬ ∃ R : A → A → Prop, ∀ p : A → Nat, ∀ i j, R i j ↔ p i = p j := by
  classical
  rintro ⟨R,h⟩
  have a := (h (fun _ => 0) x y).mpr rfl
  have b := (h (fun t => if t = y then 1 else 0) x y).mp a
  simp [ne] at b
#print axioms silent
#print axioms triangle
#print axioms lower
#print axioms certify
end Intent
