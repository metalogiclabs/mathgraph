import Hard
namespace Bound
abbrev State := List (E × Nat × Nat)
def Valid (s : State) := ∀ z ∈ s, Hard z.2.1 z.1 z.2.2
def test (s : State) (g h : Graph) (p : C) (d i j k : Nat) : Bool :=
 decide (h.n = g.n ∧ (2^d < h.size ∨ (h.edges,h.n,d) ∈ s) ∧
   sep h.edges p i j ∧ sep h.edges p i k ∧ sep h.edges p j k) &&
 mapOK g h p && (List.range g.n).all (fun a => p a < g.n)
theorem test_ok {s : State} (vs : Valid s) {g h : Graph} (safeh : safe h)
    {p : C} {d i j k : Nat} (t : test s g h p d i j k = true) :
    Route g.n g.edges d i j k := by
 obtain ⟨a,b⟩ := Bool.and_eq_true_iff.mp t
 obtain ⟨c,e⟩ := Bool.and_eq_true_iff.mp a
 obtain ⟨l,v,r⟩ := of_decide_eq_true c
 have hh : Hard h.n h.edges d := v.elim (obstruct safeh) (fun w => vs _ w)
 have m := soundmap e
 rw [l] at hh m
 exact ⟨h.edges,p,hh,m,fun a ha => of_decide_eq_true (List.all_eq_true.mp b a (List.mem_range.mpr ha)),r⟩
def validate (a : Array Graph) (s : State) (g : Graph) (d : Nat) (v : Array Nat) :=
 decide (0 < g.n) &&
 (List.range g.n).all fun i => (List.range g.n).all fun j => (List.range g.n).all fun k =>
   let offset := 2*((i*g.n+j)*g.n+k)
   let id := v[offset]?.getD 0
   if he : id < a.size then test s g a[id] (index (v[offset+1]?.getD 0)) d i j k else false
theorem validate_ok {a : Array Graph} (va : Trusted a) {s : State} (vs : Valid s)
    {g : Graph} {d : Nat} {v : Array Nat} (t : validate a s g d v = true) :
    Hard g.n g.edges (d+1) := by
 obtain ⟨pos,w⟩ := Bool.and_eq_true_iff.mp t
 apply step (of_decide_eq_true pos)
 intro i hi j hj k hk
 have u := List.all_eq_true.mp (List.all_eq_true.mp (List.all_eq_true.mp w i
   (List.mem_range.mpr hi)) j (List.mem_range.mpr hj)) k (List.mem_range.mpr hk)
 dsimp only at u
 split at u
 · exact test_ok vs (va _ (Array.getElem_mem _)) u
 · contradiction
def install (a : Array Graph) (s : State) (l : List Nat) : State :=
 match l with
 | i::d::v =>
   if h : i < a.size then
    if validate a s a[i] d v.toArray then (a[i].edges,a[i].n,d+1)::s else s
   else s
 | _ => s
theorem install_ok {a : Array Graph} (va : Trusted a) {s : State} (vs : Valid s)
 (l : List Nat) : Valid (install a s l) := by
 unfold install
 split
 · split
   · split
     · rename_i ok
       intro z hz
       rcases List.mem_cons.mp hz with rfl | h
       · exact validate_ok va vs ok
       · exact vs _ h
     · exact vs
   · exact vs
 · exact vs
def build (f r : String) := ((r.splitOn "\n").map vals).foldl (install (pool f)) []
theorem build_ok (f r : String) : Valid (build f r) := by
 have aux (l : List (List Nat)) (s : State) (v : Valid s) :
   Valid (l.foldl (install (pool f)) s) := by
    induction l generalizing s with
    | nil => exact v
    | cons h t ih => exact ih _ (install_ok (pool_ok f) v h)
 exact aux _ _ (by simp [Valid])
#print axioms build_ok
end Bound
