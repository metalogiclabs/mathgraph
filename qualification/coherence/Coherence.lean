import Std
namespace Coherence

-- A ruling is supplied by a reviewed evidence registry. A missing
-- ruling is never inferred from observed acceptance or rejection.
inductive Rule where
  | required | optional | forbidden | unresolved
  deriving DecidableEq, Repr
open Rule

-- Scope and interpretation of a cited clause are reviewed inputs.
-- A local choice is admitted only at a cited open question. Strings are
-- trimmed on input. No attempt to authenticate signatures or parse prose.
structure Evidence where
  citation : String
  source : Rule
  delegated : Bool
  owner : String
  choice : Rule
  reason : String
  deriving Repr

def decideSource (e : Evidence) : Rule :=
  if e.citation = "" then unresolved
  else if e.delegated then
    if e.source = unresolved ∧ e.owner ≠ "" ∧ e.reason ≠ "" then e.choice else unresolved
  else if e.owner = "" ∧ e.reason = "" ∧ e.choice = unresolved then e.source else unresolved

def settle : List Evidence → Rule
  | [] => unresolved
  | e :: es =>
    if es.all (fun x => decide (decideSource x = decideSource e)) then decideSource e
    else unresolved

theorem unanimity (es : List Evidence) (r : Rule) (hr : r ≠ unresolved) :
    settle es = r ↔ es ≠ [] ∧ ∀ e ∈ es, decideSource e = r := by
  cases es with
  | nil => simp [settle,Ne.symm hr]
  | cons a l =>
    simp only [settle,List.all_eq_true,decide_eq_true_eq]
    split
    · rename_i h
      constructor
      · intro e
        refine ⟨by simp,?_⟩
        intro x hx
        rcases List.mem_cons.mp hx with rfl | g
        · exact e
        · exact (h x g).trans e
      · exact fun h => h.2 a (by simp)
    · rename_i h
      constructor
      · intro e; exact False.elim (hr e.symm)
      · intro g
        exfalso
        apply h
        intro x hx
        exact (g.2 x (List.mem_cons_of_mem _ hx)).trans (g.2 a (by simp)).symm

theorem provenance (e : Evidence) (h : decideSource e ≠ unresolved) :
    e.citation ≠ "" ∧
      ((e.delegated = false ∧ decideSource e = e.source) ∨
       (e.delegated = true ∧ e.source = unresolved ∧ e.owner ≠ "" ∧
        e.reason ≠ "" ∧ decideSource e = e.choice)) := by
  unfold decideSource at *
  split at h
  · contradiction
  · rename_i cit
    refine ⟨cit,?_⟩
    rw [ite_eq_right cit]
    by_cases d : e.delegated = true
    · rw [ite_eq_left d] at h ⊢
      split at h
      · rename_i g
        exact Or.inr ⟨d,g.1,g.2.1,g.2.2,ite_eq_left g⟩
      · contradiction
    · rw [ite_eq_right d] at h ⊢
      split at h
      · rename_i g
        exact Or.inl ⟨by cases z : e.delegated <;> simp_all,ite_eq_left g⟩
      · contradiction
#print axioms unanimity
#print axioms provenance

structure Row where
  key : Nat
  rule : Rule
  actual : Bool
  deriving DecidableEq, Repr

def p1 (r : Row) := r.rule = forbidden → r.actual = false
def p2 (r : Row) := r.rule = required → r.actual = true
def p3 (r : Row) := r.rule ≠ unresolved

inductive Finding where
  | pass | excess | missing | unknown
  deriving DecidableEq, Repr

def check (r : Row) : Finding :=
  match r.rule, r.actual with
  | forbidden, true => .excess
  | required, false => .missing
  | unresolved, _ => .unknown
  | _, _ => .pass

theorem spec (r : Row) :
    (check r = .pass ↔ p1 r ∧ p2 r ∧ p3 r) ∧
    (check r = .excess ↔ ¬ p1 r) ∧
    (check r = .missing ↔ ¬ p2 r) ∧
    (check r = .unknown ↔ ¬ p3 r) := by
  obtain ⟨k,s,b⟩ := r
  cases s <;> cases b <;> simp [check,p1,p2,p3]

def failures (rs : List Row) := rs.filter fun r => decide (check r ≠ .pass)

theorem witnesses (rs : List Row) (r : Row) :
    r ∈ failures rs ↔ r ∈ rs ∧ ¬ (p1 r ∧ p2 r ∧ p3 r) := by
  simp [failures,(spec r).1]

theorem clean (rs : List Row) :
    failures rs = [] ↔ ∀ r ∈ rs, p1 r ∧ p2 r ∧ p3 r := by
  constructor
  · intro e r h
    apply Classical.byContradiction
    intro bad
    have a := (witnesses rs r).mpr ⟨h,bad⟩
    rw [e] at a
    contradiction
  · intro h
    cases e : failures rs with
    | nil => rfl
    | cons r t =>
      have a := (witnesses rs r).mp (by rw [e]; simp)
      exact False.elim (a.2 (h r a.1))

-- The decision key contains exactly the information visible to a gate.
def lawful (rs : List Row) (gate : Nat → Bool) :=
  ∀ r ∈ rs, (r.rule = required → gate r.key = true) ∧
    (r.rule = forbidden → gate r.key = false) ∧ r.rule ≠ unresolved

def least (rs : List Row) (k : Nat) : Bool :=
  rs.any fun r => decide (r.key = k ∧ r.rule = required)

def collision (rs : List Row) :=
  ∃ a ∈ rs, ∃ b ∈ rs, a.key = b.key ∧ a.rule = required ∧ b.rule = forbidden

theorem unavoidable {rs : List Row} {g : Nat → Bool} (h : lawful rs g)
    (k : Nat) (e : least rs k = true) : g k = true := by
  simp only [least,List.any_eq_true,decide_eq_true_eq] at e
  obtain ⟨a,ha,rfl,f⟩ := e
  exact (h a ha).1 f

theorem synthesis (rs : List Row) :
    (∃ g, lawful rs g) ↔ (∀ r ∈ rs, p3 r) ∧ ¬ collision rs := by
  constructor
  · rintro ⟨g,h⟩
    refine ⟨fun r a => (h r a).2.2, ?_⟩
    rintro ⟨a,ha,b,hb,e,h1,h2⟩
    have u := (h a ha).1 h1
    rw [e,(h b hb).2.1 h2] at u
    contradiction
  · rintro ⟨known,no⟩
    refine ⟨least rs, ?_⟩
    intro r hr
    refine ⟨?_,?_,known r hr⟩
    · intro h
      simp only [least,List.any_eq_true,decide_eq_true_eq]
      exact ⟨r,hr,rfl,h⟩
    · intro h
      cases e : least rs r.key with
      | false => rfl
      | true =>
        simp only [least,List.any_eq_true,decide_eq_true_eq] at e
        obtain ⟨a,ha,eq,u⟩ := e
        exact False.elim (no ⟨a,ha,r,hr,eq,u,h⟩)

theorem separates {D : Type} (tag : Row → D) (g : Nat → D → Bool)
    (a b : Row) (e : a.key = b.key) (ha : g a.key (tag a) = true)
    (hb : g b.key (tag b) = false) : tag a ≠ tag b := by
  intro h
  rw [e,h,hb] at ha
  contradiction
#print axioms separates
#print axioms spec
#print axioms witnesses
#print axioms clean
#print axioms synthesis
#print axioms unavoidable
end Coherence
