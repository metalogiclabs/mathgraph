import Bound
namespace Bound
structure Graph where
 n : Nat
 edges : E
 size : Nat
deriving Inhabited
def safe (g : Graph) := Wide g.n g.edges g.size
def mapOK (g h : Graph) (p : C) : Bool :=
  (List.range h.n).all (fun i => (List.range g.n).any fun j => p j == i) &&
  g.edges.all (fun z => decide (link h.edges (p z.1) (p z.2)))
theorem soundmap {g h : Graph} {p : C} (v : mapOK g h p = true) :
    Move g.n g.edges h.n h.edges p := by
  obtain ⟨a,b⟩ := Bool.and_eq_true_iff.mp v
  constructor
  · intro i hi
    obtain ⟨j,hj,e⟩ := List.any_eq_true.mp (List.all_eq_true.mp a i (List.mem_range.mpr hi))
    exact ⟨j,List.mem_range.mp hj,eq_of_beq e⟩
  · intro z hz
    exact of_decide_eq_true (List.all_eq_true.mp b z hz)
def mergeOK (g l r : Graph) (s t : Nat) (p q : C) :=
  decide (s < g.n ∧ t < g.n ∧ p s = p t ∧ link r.edges (q s) (q t) ∧
    g.size = l.size+r.size) && mapOK g l p && mapOK g r q
theorem soundmerge {g l r : Graph} {s t : Nat} {p q : C} (a : safe l) (b : safe r)
    (z : mergeOK g l r s t p q = true) : safe g := by
  obtain ⟨u,v⟩ := Bool.and_eq_true_iff.mp z
  obtain ⟨w,y⟩ := Bool.and_eq_true_iff.mp u
  obtain ⟨i,j,k,o,e⟩ := of_decide_eq_true w
  unfold safe
  rw [e]
  exact split (soundmap y) (soundmap v) s t i j k o a b
def index (p i : Nat) := (p / 12^i)%12
def vals (s : String) := (s.splitOn ",").map (fun t => t.toNat?.getD 0)
def graph (n m : Nat) (edges : List Nat) : Graph :=
  ⟨n,edges.map (fun i => (i/12,i%12)),m⟩
def push (a : Array Graph) (row : List Nat) : Array Graph :=
  match row with
  | n::m::x::y::i::j::p::q::es =>
    let g := graph n m es
    if m = 1 then
      if es.all (fun b => b/12 != b%12) then a.push g else a
    else if h : x < a.size ∧ y < a.size then
      if mergeOK g a[x] a[y] i j (index p) (index q) then a.push g else a
    else a
  | _ => a
def Trusted (a : Array Graph) := ∀ g ∈ a, safe g
theorem add {a : Array Graph} (s : Trusted a) {g : Graph} (t : safe g) : Trusted (a.push g) := by
  intro v hv
  rcases Array.mem_push.mp hv with h|rfl
  · exact s v h
  · exact t
theorem push_ok {a : Array Graph} (s : Trusted a) (row : List Nat) : Trusted (push a row) := by
  unfold push
  split
  · rename_i n m x y i j p q es
    dsimp only
    split
    · subst m
      split
      · rename_i he
        apply add s
        apply singleton
        intro z hz
        obtain ⟨b,hb,rfl⟩ := List.mem_map.mp hz
        simpa using (List.all_eq_true.mp he b hb)
      · exact s
    · split
      · split
        · rename_i ok
          exact add s (soundmerge (s _ (Array.getElem_mem _)) (s _ (Array.getElem_mem _)) ok)
        · exact s
      · exact s
  · exact s
def pool (s : String) := ((s.splitOn "\n").map vals).foldl push #[]
theorem pool_ok (s : String) : Trusted (pool s) := by
  have step (l : List (List Nat)) (a : Array Graph) (ok : Trusted a) :
      Trusted (l.foldl push a) := by
    induction l generalizing a with
    | nil => exact ok
    | cons h t ih => exact ih _ (push_ok ok h)
  exact step _ _ (by simp [Trusted])
end Bound
