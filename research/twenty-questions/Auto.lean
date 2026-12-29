import Std
namespace Auto

-- Pigeonhole bound without extra libraries.
theorem bound {n m : Nat} (f : Fin n → Fin m)
    (inj : ∀ i j, f i = f j → i = j) : n ≤ m := by
  induction n generalizing m with
  | zero => exact Nat.zero_le _
  | succ n ih =>
    cases m with
    | zero => exact Fin.elim0 (f 0)
    | succ m =>
      let a := (f 0).val
      have ne (i : Fin n) : (f i.succ).val ≠ a := by
        intro e
        have z : i.succ = 0 := inj _ _ (Fin.ext e)
        exact Fin.succ_ne_zero i z
      let g : Fin n → Fin m := fun i =>
        ⟨if (f i.succ).val < a then (f i.succ).val else (f i.succ).val - 1, by
          have := ne i
          split <;> unfold a at * <;> omega⟩
      apply Nat.succ_le_succ
      apply ih g
      intro i j e
      have h := congrArg Fin.val e
      have ni := ne i
      have nj := ne j
      apply Fin.succ_inj.mp
      apply inj
      apply Fin.ext
      change (if (f i.succ).val < a then (f i.succ).val else (f i.succ).val - 1) =
        (if (f j.succ).val < a then (f j.succ).val else (f j.succ).val - 1) at h
      split at h <;> split at h <;> omega

variable {n k m c : Nat}
abbrev Policy (k : Nat) := List Nat → List (Fin k)
structure Machine (n k : Nat) where
  out : Fin n → Nat
  go : Fin n → Fin k → Fin n

def Machine.observe (M : Machine n k) (x : Fin n) (w : List (Fin k)) :=
  M.out (w.foldl M.go x)

def Same (M : Machine n k) (x y : Fin n) := ∀ w, M.observe x w = M.observe y w

-- History contains prior answers in reverse order or zeros in fixed mode.
def trace (M : Machine n k) (ad : Bool) (p : Policy k) (x : Fin n)
    (h : List Nat) : Nat → List Nat
  | 0 => []
  | d+1 =>
    let y := M.observe x (p h)
    y :: trace M ad p x ((if ad then y else 0)::h) d

structure Data (n k m c : Nat) where
  sys : Machine n k
  cls : Fin n → Fin m
  rep : Fin m → Fin n
  col : Fin c → Fin n → Nat
  base : Fin c
  pre : Fin c → Fin k → Fin c

structure Valid (D : Data n k m c) : Prop where
  onto : ∀ i, D.cls (D.rep i) = i
  stable : ∀ x, D.sys.out x = D.sys.out (D.rep (D.cls x)) ∧
    ∀ a, D.cls (D.sys.go x a) = D.cls (D.sys.go (D.rep (D.cls x)) a)
  first : ∀ x, D.col D.base x = D.sys.out x
  closed : ∀ i a x, D.col (D.pre i a) x = D.col i (D.sys.go x a)

variable {D : Data n k m c}
theorem covered (v : Valid D) (w : List (Fin k)) :
    ∃ i, ∀ x, D.sys.observe x w = D.col i x := by
  induction w with
  | nil => exact ⟨D.base, fun x => (v.first x).symm⟩
  | cons a t ih =>
    obtain ⟨i,h⟩ := ih
    exact ⟨D.pre i a,fun x => (h (D.sys.go x a)).trans (v.closed i a x).symm⟩

theorem preserve (v : Valid D) (x y : Fin n) (e : D.cls x = D.cls y) :
    Same D.sys x y := by
  intro w
  induction w generalizing x y with
  | nil =>
    change D.sys.out x = D.sys.out y
    rw [(v.stable x).1, (v.stable y).1,e]
  | cons a t ih =>
    apply ih (D.sys.go x a) (D.sys.go y a)
    rw [(v.stable x).2 a,(v.stable y).2 a,e]

theorem indist {M : Machine n k} {x y : Fin n} (h : Same M x y)
    (ad : Bool) (p : Policy k) (s : List Nat) (d : Nat) :
    trace M ad p x s d = trace M ad p y s d := by
  induction d generalizing s with
  | zero => rfl
  | succ d ih => simp only [trace,h (p s),ih]

def Separates (D : Data n k m c) (ad : Bool) (p : Policy k) (d : Nat) :=
  ∀ x y, trace D.sys ad p x [] d = trace D.sys ad p y [] d → D.cls x = D.cls y

abbrev Pairs (n : Nat) := List (Fin n × Fin n)
def leftOver (D : Data n k m c) (ad : Bool) (L : Pairs n) (i : Fin c) (r : Nat) :=
  L.filter fun (x,y) => (D.col i x == D.col i y) && (!ad || D.col i x == r)

-- A true result witnesses a surviving pair against every possible question.
def hard (D : Data n k m c) (ad : Bool) (choices : List Nat) (L : Pairs n) : Nat → Bool
  | 0 => !L.isEmpty
  | d+1 => !L.isEmpty && (List.finRange c).all fun i =>
      choices.any fun r => hard D ad choices (leftOver D ad L i r) d

theorem obstruction (v : Valid D) (ad : Bool) (p : Policy k)
    (choices : List Nat) (L : Pairs n) (s : List Nat) (d b : Nat)
    (hb : b ≤ d) (h : hard D ad choices L d = true) :
    ∃ z ∈ L, trace D.sys ad p z.1 s b = trace D.sys ad p z.2 s b := by
  induction d generalizing s b L with
  | zero =>
    have : b = 0 := by omega
    subst b
    cases L with
    | nil => simp [hard] at h
    | cons z l => exact ⟨z,by simp,rfl⟩
  | succ d ih =>
    simp only [hard,Bool.and_eq_true,List.all_eq_true,List.any_eq_true] at h
    cases b with
    | zero =>
      cases L with
      | nil => simp at h
      | cons z l => exact ⟨z,by simp,rfl⟩
    | succ b =>
      obtain ⟨i,eq⟩ := covered v (p s)
      obtain ⟨r,_,hr⟩ := h.2 i (by
        apply List.mem_iff_getElem.mpr
        exact ⟨i.val,by simp,by simp⟩)
      obtain ⟨⟨x,y⟩,hz,ht⟩ := ih _ ((if ad then r else 0)::s) b (by omega) hr
      simp only [leftOver,List.mem_filter,Bool.and_eq_true,beq_iff_eq] at hz
      refine ⟨(x,y),hz.1,?_⟩
      have a := hz.2.1
      have f : (if ad then D.col i x else 0) = (if ad then r else 0) := by
        cases ad
        · rfl
        · simpa using hz.2.2
      simp only [trace,eq,← a,f]
      exact congrArg (List.cons _) ht

def Adequate (M : Machine n k) (ad : Bool) (p : Policy k) (d : Nat) :=
  ∀ x y, trace M ad p x [] d = trace M ad p y [] d → Same M x y

def Sharp (D : Data n k m c) (ad : Bool) (p : Policy k) (d : Nat) :=
  Adequate D.sys ad p d ∧ ∀ (q : Policy k) b, Adequate D.sys ad q b → d ≤ b

theorem identify (v : Valid D) {ad : Bool} {p : Policy k} {d : Nat}
    (sep : Separates D ad p d) :
    (∀ x y, D.cls x = D.cls y ↔ Same D.sys x y) ∧
    (∀ r, ∀ f : Fin n → Fin r, (∀ x y, f x = f y → Same D.sys x y) → m ≤ r) := by
  have e (x y : Fin n) (h : Same D.sys x y) := sep x y (indist h ad p [] d)
  refine ⟨fun x y => ⟨preserve v x y, e x y⟩,?_⟩
  intro r f h
  apply bound (fun i => f (D.rep i))
  intro i j t
  have q := e _ _ (h _ _ t)
  rwa [v.onto,v.onto] at q

theorem optimal (v : Valid D) (ad : Bool) (p : Policy k) (d : Nat)
    (L : Pairs n) (choices : List Nat)
    (sep : Separates D ad p d)
    (diff : L.all (fun z => D.cls z.1 != D.cls z.2) = true)
    (lower : d = 0 ∨ hard D ad choices L (d-1) = true) :
    Sharp D ad p d := by
  refine ⟨fun x y e => preserve v x y (sep x y e),?_⟩
  intro q b good
  apply Nat.le_of_not_gt
  intro lt
  obtain ⟨z,hz,ht⟩ := obstruction v ad q choices L [] (d-1) b (by omega)
    (lower.resolve_left (by omega))
  have e := ((identify v sep).1 z.1 z.2).mpr (good _ _ ht)
  have f := List.all_eq_true.mp diff z hz
  simp [e] at f

#print axioms identify
#print axioms optimal
end Auto
