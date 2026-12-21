import Init
namespace Boundary
variable {X : Type}
abbrev H (X : Type) := (X → Bool) → Prop
def FiniteClass (C : H X) := ∃ fs : List (X → Bool), ∀ f, C f → f ∈ fs
def Separates (C : H X) (xs : List X) :=
  ∀ f g, C f → C g → (∀ x ∈ xs, f x = g x) → f = g
def Fixed (C : H X) := ∃ xs, Separates C xs
inductive Tree (X : Type) where
  | leaf (f : X → Bool)
  | ask (x : X) (no yes : Tree X)
def run (f : X → Bool) : Tree X → (X → Bool)
  | .leaf g => g
  | .ask x a b => if f x then run f b else run f a
def Learns (C : H X) := ∃ t : Tree X, ∀ f, C f → run f t = f

def leaves : Tree X → List (X → Bool)
  | .leaf f => [f]
  | .ask _ a b => leaves a ++ leaves b
theorem necessary (C : H X) : Learns C → FiniteClass C := by
  rintro ⟨t,ok⟩
  refine ⟨leaves t, ?_⟩
  intro f hf
  rw [← ok f hf]
  clear ok
  induction t with
  | leaf => simp [leaves,run]
  | ask x a b ia ib =>
    cases e : f x <;> simp [run,e,leaves,ia,ib]

theorem sufficesFinite (C : H X) : FiniteClass C → Fixed C := by
  classical
  rintro ⟨fs,h⟩
  have distinguish (f g : X → Bool) :
      ∃ xs : List X, (∀ x ∈ xs, f x = g x) → f = g := by
    by_cases eq : f = g
    · exact ⟨[],fun _ => eq⟩
    · have ex : ∃ x, f x ≠ g x := by
        apply Classical.byContradiction
        intro no
        exact eq (funext fun x => Classical.byContradiction fun ne => no ⟨x,ne⟩)
      obtain ⟨x,hx⟩ := ex
      exact ⟨[x],fun e => (hx (e x (by simp))).elim⟩
  let probes := fun f g => Classical.choose (distinguish f g)
  refine ⟨fs.flatMap (fun f => fs.flatMap (probes f)), ?_⟩
  intro f g hf hg agree
  apply Classical.choose_spec (distinguish f g)
  intro x hx
  exact agree x (List.mem_flatMap.mpr ⟨f,h f hf,List.mem_flatMap.mpr ⟨g,h g hg,hx⟩⟩)

theorem fromFixed (xs : List X) (C : H X) (h : Separates C xs) : Learns C := by
  classical
  induction xs generalizing C with
  | nil =>
    by_cases ex : ∃ f, C f
    · obtain ⟨f,hf⟩ := ex
      exact ⟨.leaf f,fun g hg => h f g hf hg (by simp)⟩
    · exact ⟨.leaf (fun _ => false),fun f hf => (ex ⟨f,hf⟩).elim⟩
  | cons x xs ih =>
    have side (b : Bool) : Learns (fun f => C f ∧ f x = b) := by
      apply ih
      rintro f g ⟨hf,ef⟩ ⟨hg,eg⟩ eq
      apply h f g hf hg
      intro y hy
      rcases List.mem_cons.mp hy with rfl | ht
      · exact ef.trans eg.symm
      · exact eq y ht
    obtain ⟨a,ha⟩ := side false
    obtain ⟨b,hb⟩ := side true
    refine ⟨.ask x a b, ?_⟩
    intro f hf
    cases e : f x
    · simpa [run,e] using ha f ⟨hf,e⟩
    · simpa [run,e] using hb f ⟨hf,e⟩

theorem criterion (C : H X) : Learns C ↔ FiniteClass C := by
  refine ⟨necessary C,fun h => ?_⟩
  obtain ⟨xs,ok⟩ := sufficesFinite C h
  exact fromFixed xs C ok

theorem noGreatest : ¬ ∃ C : H Nat, Learns C ∧
    ∀ D : H Nat, Learns D → ∀ f, D f → C f := by
  rintro ⟨C,h,top⟩
  have all (f : Nat → Bool) : C f :=
    top (fun g => f = g) ⟨.leaf f,fun _ e => e⟩ f rfl
  obtain ⟨xs,sep⟩ := sufficesFinite C (necessary C h)
  let k := xs.sum + 1
  have skip : ∀ x ∈ xs, x ≠ k := by
    intro x hx
    have aux (ys : List Nat) (m : x ∈ ys) : x ≤ ys.sum := by
      induction ys with
      | nil => contradiction
      | cons y ys ih =>
        rw [List.sum_cons]
        rcases List.mem_cons.mp m with rfl | ht
        · omega
        · have := ih ht
          omega
    have := aux xs hx
    unfold k
    omega
  have eq := sep (fun _ => false) (fun x => decide (x = k)) (all _) (all _)
    (fun x hx => by simp [skip x hx])
  have bad := congrFun eq k
  simp at bad
#print axioms criterion
#print axioms noGreatest
end Boundary
