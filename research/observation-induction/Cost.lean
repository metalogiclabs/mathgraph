import Std
namespace Cost
abbrev Word := List Nat
-- The active state is the remaining word, reset consumes the mismatch.
def step (target : Word) (rest : Word) (a : Nat) : Word :=
  match rest with
  | [] => target
  | b :: bs => if a = b then bs else target
def hits (target q : Word) : Prop := q.foldl (step target) target = []

theorem invariant (t q r : Word) (h : q.foldl (step t) r = []) :
    q = r ∨ ∃ u, q = u ++ t := by
  induction q generalizing r with
  | nil =>
    simp at h
    exact Or.inl h.symm
  | cons a q ih =>
    have hu := ih (step t r a) h
    rcases hu with hu | ⟨u,hu⟩
    · cases r with
      | nil => exact Or.inr ⟨[a],by simp [hu,step]⟩
      | cons b bs =>
        by_cases e : a = b
        · simp [step,e] at hu
          exact Or.inl (by simp [e,hu])
        · exact Or.inr ⟨[a],by simp [hu,step,e]⟩
    · exact Or.inr ⟨a::u,by simp [hu]⟩

theorem suffixHit (t q : Word) (h : hits t q) :
    q.reverse.take t.length = t.reverse := by
  rcases invariant t q t h with e | ⟨u,e⟩
  · rw [e]
    exact List.take_of_length_le (by simp)
  · simp [e]

theorem singleton (x y q : Word) (len : x.length = y.length)
    (a : hits x q) (b : hits y q) : x = y := by
  have h := suffixHit x q a
  rw [len, suffixHit y q b] at h
  simpa using congrArg List.reverse h.symm

theorem own (t : Word) : hits t t := by
  suffices g : ∀ r : Word, r.foldl (step t) r = [] from g t
  intro r
  induction r with
  | nil => rfl
  | cons a r ih => simpa [step] using ih

-- The all-negative path of an adaptive tree must cover every possible target
-- to distinguish them from the always-negative system.
def Covers (xs qs : List Word) := ∀ x ∈ xs, ∃ q ∈ qs, hits x q

theorem lower (n : Nat) (xs qs : List Word) (nd : xs.Nodup)
    (len : ∀ x ∈ xs, x.length = n) (cov : Covers xs qs) :
    xs.length ≤ qs.length := by
  induction xs generalizing qs with
  | nil => simp
  | cons x xs ih =>
    obtain ⟨q,hq,hx⟩ := cov x (by simp)
    obtain ⟨absent,tail⟩ := List.nodup_cons.mp nd
    have smaller : Covers xs (qs.erase q) := by
      intro y hy
      obtain ⟨p,hp,hit⟩ := cov y (by simp [hy])
      have ne : p ≠ q := by
        intro eq
        subst p
        have e := singleton x y q ((len x (by simp)).trans (len y (by simp [hy])).symm) hx hit
        exact absent (e.symm ▸ hy)
      exact ⟨p,(List.mem_erase_of_ne ne).mpr hp,hit⟩
    have b := ih _ tail (fun y hy => len y (by simp [hy])) smaller
    rw [List.length_erase_of_mem hq] at b
    have pos : 0 < qs.length := List.length_pos_of_mem hq
    simp only [List.length_cons]
    omega

theorem minimum (n : Nat) (xs : List Word) (nd : xs.Nodup)
    (len : ∀ x ∈ xs, x.length = n) :
    Covers xs xs ∧ ∀ qs, Covers xs qs → xs.length ≤ qs.length :=
  ⟨fun x hx => ⟨x,hx,own x⟩,fun qs => lower n xs qs nd len⟩
#print axioms minimum
#print axioms singleton

inductive Plan where
  | stop
  | ask (q : Word) (no yes : Plan)

def negatives : Plan → List Word
  | .stop => []
  | .ask q no _ => q :: negatives no

def finds (t : Word) : Plan → Prop
  | .stop => False
  | .ask q no _ => hits t q ∨ finds t no

theorem adaptive (n : Nat) (xs : List Word) (nd : xs.Nodup)
    (len : ∀ x ∈ xs, x.length = n) (p : Plan)
    (ok : ∀ x ∈ xs, finds x p) : xs.length ≤ (negatives p).length := by
  apply lower n xs _ nd len
  intro x hx
  have h := ok x hx
  clear ok
  induction p with
  | stop => exact False.elim h
  | ask q no yes ih _ =>
    rcases h with hit | later
    · exact ⟨q,by simp [negatives],hit⟩
    · obtain ⟨u,m,a⟩ := ih later
      exact ⟨u,by simp [negatives,m],a⟩
#print axioms adaptive

-- A known length permits inferring the third symbol after two negative bits.
def away (t p : Word) : Bool := decide (p.foldl (step t) t ≠ t)
def pick (bit : Word → Bool) (p : Word) : Nat :=
  if bit (p ++ [0]) then 0 else if bit (p ++ [1]) then 1 else 2

def build (bit : Word → Bool) (p : Word) : Nat → Word
  | 0 => p
  | n+1 => build bit (p ++ [pick bit p]) n

theorem guided (t r p : Word) (range : ∀ a ∈ t, a < 3)
    (path : t = p ++ r) (state : p.foldl (step t) t = r) :
    build (away t) p r.length = t := by
  induction r generalizing p with
  | nil => simpa [build] using path.symm
  | cons a r ih =>
    have bound := range a (by rw [path]; simp)
    have ne : r ≠ t := by
      have h := congrArg List.length path
      simp at h
      intro eq
      have e := congrArg List.length eq
      omega
    have sel : pick (away t) p = a := by
      have cases3 : a = 0 ∨ a = 1 ∨ a = 2 := by omega
      rcases cases3 with h | h | h <;> subst a <;>
        simp [pick, away, List.foldl_append, state, step, ne]
    rw [List.length_cons, build, sel]
    apply ih
    · simpa using path
    · simp [List.foldl_append, state, step]

theorem recover (t : Word) (range : ∀ a ∈ t, a < 3) :
    build (away t) [] t.length = t :=
  guided t t [] range rfl rfl

-- No terminal-only plan with fewer than |xs| trials can cover xs.
-- One extra Boolean suffices within 2*n+1 queries (including confirmation).
theorem gap (n : Nat) (xs : List Word) (nd : xs.Nodup)
    (len : ∀ t ∈ xs, t.length = n)
    (range : ∀ t ∈ xs, ∀ a ∈ t, a < 3)
    (big : 2*n+1 < xs.length) :
    (∀ p : Plan, (negatives p).length ≤ 2*n+1 → ¬ ∀ t ∈ xs, finds t p) ∧
    (∀ t ∈ xs, hits t (build (away t) [] n)) := by
  constructor
  · intro p budget ok
    have b := adaptive n xs nd len p ok
    omega
  · intro t ht
    have e := recover t (range t ht)
    rw [len t ht] at e
    rw [e]
    exact own t
#print axioms gap

-- Indexed experiment syntax enforces a worst-case budget independently of build.
inductive BitTree : Nat → Type where
  | done (w : Word) : BitTree 0
  | query {d : Nat} (w : Word) (yes no : BitTree d) : BitTree (d+1)

def execute (b : Word → Bool) : {d : Nat} → BitTree d → Word
  | _, .done w => w
  | _, .query w y n => if b w then execute b y else execute b n

def design (p : Word) : (n : Nat) → BitTree (2*n)
  | 0 => .done p
  | n+1 =>
    let a := design (p ++ [0]) n
    let b := design (p ++ [1]) n
    let c := design (p ++ [2]) n
    .query (p ++ [0]) (.query (p ++ [1]) a a) (.query (p ++ [1]) b c)

theorem budget (b : Word → Bool) (p : Word) (n : Nat) :
    execute b (design p n) = build b p n := by
  induction n generalizing p with
  | zero => rfl
  | succ n ih =>
    cases h : b (p ++ [0]) <;> cases j : b (p ++ [1]) <;>
      simp [design,execute,pick,build,h,j,ih]

theorem certified (n : Nat) : ∃ tree : BitTree (2*n),
    ∀ t : Word, t.length = n → (∀ a ∈ t, a < 3) → hits t (execute (away t) tree) := by
  refine ⟨design [] n, ?_⟩
  intro t len bound
  rw [budget, ← len, recover t bound]
  exact own t
#print axioms certified
end Cost
