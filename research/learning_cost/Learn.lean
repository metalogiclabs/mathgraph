import Init
namespace Learn
abbrev Q := Fin 8
abbrev A := Fin 3
abbrev E := Fin 24
abbrev W := List A
abbrev Suite := List W
abbrev Rule := E → Bool

def edge (q : Q) (a : A) : E := ⟨3*q.val+a.val, by omega⟩
def nextQ (q : Q) (a : A) : Q := ⟨(q.val ||| (1 <<< a.val)) % 8, by omega⟩
def walk (q : Q) : W → List E
  | [] => []
  | a::w => edge q a :: walk (nextQ q a) w
def visits (xs : Suite) := xs.flatMap (walk 0)
def answers (f : Rule) (xs : Suite) := (visits xs).map f
def identifies (xs : Suite) (f : Rule) :=
  ∀ g : Rule, answers f xs = answers g xs → f = g

theorem necessary (xs : Suite) (f : Rule) (h : identifies xs f) (e : E) : e ∈ visits xs := by
  apply Decidable.byContradiction
  intro miss
  let g : Rule := fun d => if d = e then !(f d) else f d
  have eq : answers f xs = answers g xs := by
    apply List.map_congr_left
    intro d hd
    have ne : d ≠ e := fun he => miss (he ▸ hd)
    simp [g, ne]
  have bad := congrFun (h g eq) e
  simp [g] at bad

theorem sufficient (xs : Suite) (h : ∀ e : E, e ∈ visits xs) (f : Rule) : identifies xs f := by
  intro g eq
  funext e
  have aux (es : List E) (he : e ∈ es) (hm : es.map f = es.map g) : f e = g e := by
    induction es with
    | nil => contradiction
    | cons a l ih =>
      simp only [List.map_cons, List.cons.injEq] at hm
      rcases List.mem_cons.mp he with rfl | ht
      · exact hm.1
      · exact ih ht hm.2
  exact aux _ (h e) eq

def plan : Suite := [[0,0,1,0,1,2,0,1,2],[0,2,0,2,1],[1,1,0],[1,2,1,2,0],[2,2,0],[2,1]]
set_option maxRecDepth 8000
set_option maxHeartbeats 4000000
theorem upper : plan.length = 6 ∧ plan.flatten.length = 27 ∧ ∀ f, identifies plan f := by
  exact ⟨by decide, by decide, sufficient plan (by decide +kernel)⟩

-- The six edges that introduce a second distinct symbol.
def middle (e : E) : Bool := [4,5,6,8,12,13].contains e.val
def single (q : Q) : Bool := [1,2,4].contains q.val
def tokens (cost : Bool) (e : E) : List Nat :=
  if cost then
    if e.val < 3 then [] else if middle e then [e.val,e.val+24] else [e.val]
  else if middle e then [e.val] else []
def credit (cost : Bool) (q : Q) : Nat :=
  if cost then (single q).toNat else (q == 0 || single q).toNat

theorem step : ∀ c q a, (tokens c (edge q a)).length + credit c (nextQ q a)
    ≤ c.toNat + credit c q := by decide +kernel

theorem path (c : Bool) (w : W) (q : Q) :
    ((walk q w).flatMap (tokens c)).length ≤ w.length * c.toNat + credit c q := by
  induction w generalizing q with
  | nil => simp [walk]
  | cons a w ih =>
    have t := step c q a
    have u := ih (nextQ q a)
    simp only [walk, List.flatMap_cons, List.length_append, List.length_cons, Nat.add_mul, Nat.one_mul]
    omega

theorem bound (c : Bool) (xs : Suite) :
    ((visits xs).flatMap (tokens c)).length ≤ xs.flatten.length * c.toNat + xs.length * credit c 0 := by
  induction xs with
  | nil => simp [visits]
  | cons w ws ih =>
    have t := path c w 0
    unfold visits at *
    simp only [List.flatMap_cons,List.flatMap_append,List.length_append,List.flatten_cons,
      List.length_cons,Nat.add_mul,Nat.one_mul]
    omega

def allTokens (c : Bool) := (List.finRange 24).flatMap (tokens c)
theorem lower (xs : Suite) (f : Rule) (h : identifies xs f) :
    6 ≤ xs.length ∧ 27 ≤ xs.flatten.length := by
  have hlen (c : Bool) : (allTokens c).length ≤ xs.flatten.length * c.toNat + xs.length * credit c 0 := by
    have nd : (allTokens c).Nodup := by cases c <;> decide +kernel
    apply Nat.le_trans _ (bound c xs)
    apply nd.length_le_of_subset
    intro x hx
    obtain ⟨e,_,he⟩ := List.mem_flatMap.mp hx
    exact List.mem_flatMap.mpr ⟨e,necessary xs f h e,he⟩
  have h0 : (allTokens false).length = 6 := by decide +kernel
  have h1 : (allTokens true).length = 27 := by decide +kernel
  constructor
  · simpa [h0,credit,single] using hlen false
  · simpa [h1,credit,single] using hlen true
#print axioms upper
#print axioms lower

-- A strategy may choose a different reset input after every answer.
inductive Strategy where
  | stop (guess : Rule)
  | query (w : W) (k : List Bool → Strategy)

def play (f : Rule) : Strategy → Suite × Rule
  | .stop guess => ([], guess)
  | .query w k =>
    let r := play f (k ((walk 0 w).map f))
    (w :: r.1, r.2)

theorem sameLeaf (f g : Rule) (s : Strategy)
    (h : answers f (play f s).1 = answers g (play f s).1) :
    (play f s).2 = (play g s).2 := by
  induction s with
  | stop => rfl
  | query w k ih =>
    simp only [answers,visits,play,List.flatMap_cons,List.map_append] at h
    have q : (walk 0 w).map f = (walk 0 w).map g :=
      List.append_inj_left h (by simp)
    rw [← q] at h
    simp only [play, ← q]
    exact ih _ (List.append_cancel_left h)

theorem adaptive (s : Strategy) (correct : ∀ f, (play f s).2 = f) (f : Rule) :
    6 ≤ (play f s).1.length ∧ 27 ≤ (play f s).1.flatten.length := by
  apply lower _ f
  intro g eq
  simpa [correct] using sameLeaf f g s eq

-- Every distinct table induces a distinct observable behavior.
theorem faithful (f g : Rule)
    (same : ∀ w : W, (walk 0 w).map f = (walk 0 w).map g) : f = g := by
  apply upper.2.2 f g
  suffices ∀ xs, answers f xs = answers g xs from this plan
  intro xs
  induction xs with
  | nil => rfl
  | cons w ws ih =>
    simp only [answers, visits, List.flatMap_cons, List.map_append] at *
    rw [same w, ih]
#print axioms adaptive
#print axioms faithful
end Learn
