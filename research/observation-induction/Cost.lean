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
end Cost
