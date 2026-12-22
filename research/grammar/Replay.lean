import Init
namespace Synth
abbrev W := List Nat
abbrev Graph := List (List (Option Nat))
abbrev Table := List (W × List (Option (W × Nat)))
def edge (g : Graph) (q a : Nat) : Option Nat := (g.getD q []).getD a none
def lastOut (t : Table) (q : Nat) := (t.getD q ([],[])).1
def nextOut (t : Table) (q a : Nat) := (t.getD q ([],[])).2.getD a none

-- Inputs stored most-recent token first. Outputs in natural order.
def readState (g : Graph) : W → Option Nat
  | [] => some 0
  | a::w => (readState g w).bind (fun q => edge g q a)
def run (t : Table) : W → Option (W × Nat)
  | [] => some ([],0)
  | a::w => (run t w).bind fun (o,q) =>
    (nextOut t q a).map fun (z,r) => (o++z,r)
def emit (t : Table) (w : W) := (run t w).map fun (o,q) => o ++ lastOut t q
def ref (init : W) (suffix : List W) : W → W
  | [] => init
  | a::w => w.reverse ++ suffix.getD a []

structure Node where
  source : Nat
  ctrl : Nat
  dest : Nat
  pending : W
  deriving DecidableEq
def start : Node := ⟨0,0,0,[]⟩
def onChunk (g : Graph) (q : Nat) (xs : W) :=
  xs.foldl (fun acc x => acc.bind fun p => edge g p x) (some q)
theorem chunks (g : Graph) (o z : W) (q : Nat)
    (h : readState g o.reverse = some q) :
    readState g (o ++ z).reverse = onChunk g q z := by
  induction z generalizing o q with
  | nil => simpa [onChunk] using h
  | cons a z ih =>
    rw [show o ++ a :: z = (o ++ [a]) ++ z by simp]
    have ht : readState g (o ++ [a]).reverse = edge g q a := by simp [readState,h]
    cases e : edge g q a with
    | some r =>
      rw [ih _ r (ht.trans e)]
      simp [onChunk,e]
    | none =>
      have dead (v : W) (hv : readState g v.reverse = none) :
          ∀ xs : W, readState g (v ++ xs).reverse = none := by
        intro xs
        induction xs generalizing v with
        | nil => simpa using hv
        | cons b bs ib =>
          rw [show v ++ b::bs = (v ++ [b]) ++ bs by simp]
          exact ib _ (by simp [readState,hv])
      rw [dead _ (ht.trans e)]
      simp [onChunk,e]
      clear ih
      induction z with
      | nil => rfl
      | cons b bs ib => exact ib

def testStep (g : Graph) (t : Table) (suf : List W) (ns : List Node)
    (n : Node) (a : Nat) : Bool :=
  match edge g n.source a with
  | none => true
  | some b =>
    match nextOut t n.ctrl a with
    | none => false
    | some (z,r) => ns.any fun m =>
      m.source == b && m.ctrl == r && onChunk g n.dest z == some m.dest &&
      n.pending ++ [a] == z ++ m.pending &&
      n.pending ++ suf.getD a [] == z ++ lastOut t r

def check (g : Graph) (t : Table) (init : W) (suf : List W) (ns : List Node) (k : Nat) :=
  ns.contains start && lastOut t 0 == init &&
  ns.all fun n => (onChunk g n.dest (lastOut t n.ctrl)).isSome &&
    (List.range k).all (testStep g t suf ns n)

theorem sound (g : Graph) (t : Table) (init : W) (suf : List W) (ns : List Node)
    (k : Nat) (h : check g t init suf ns k = true)
    (w : W) (hw : ∀ a ∈ w, a < k) (valid : (readState g w).isSome) :
    emit t w = some (ref init suf w) ∧ (readState g (ref init suf w).reverse).isSome := by
  simp only [check,Bool.and_eq_true,List.contains_iff_mem,beq_iff_eq,List.all_eq_true,List.mem_range] at h
  have aux : ∃ n ∈ ns, ∃ o : W, readState g w = some n.source ∧ run t w = some (o,n.ctrl) ∧
      readState g o.reverse = some n.dest ∧ w.reverse = o ++ n.pending ∧
      ref init suf w = o ++ lastOut t n.ctrl := by
    induction w with
    | nil => exact ⟨start,h.1.1,[],rfl,rfl,rfl,rfl,h.1.2.symm⟩
    | cons a w ih =>
      have prev : (readState g w).isSome := by
        cases e : readState g w <;> simp_all only [readState,Option.bind_none,Option.isSome_none,
          Option.isSome_some,Bool.false_eq_true]
      obtain ⟨n,hn,o,src,comp,dest,eq,_⟩ := ih (fun b hb => hw b (by simp [hb])) prev
      have step := (h.2 n hn).2 a (hw a (by simp))
      obtain ⟨b,eb⟩ : ∃ b, edge g n.source a = some b := by
        simpa [readState,src,Option.isSome_iff_exists] using valid
      simp only [testStep,eb] at step
      cases er : nextOut t n.ctrl a with
      | none => simp [er] at step
      | some p =>
        obtain ⟨z,r⟩ := p
        simp only [er,List.any_eq_true,Bool.and_eq_true,beq_iff_eq] at step
        obtain ⟨m,hm,⟨⟨⟨e1,e2⟩,e3⟩,e4⟩,e5⟩ := step
        refine ⟨m,hm,o++z,?_,?_,?_,?_,?_⟩
        · simp [readState,src,eb,e1]
        · simp [run,comp,er,e2]
        · exact (chunks g o z _ dest).trans e3
        · simp [eq,List.append_assoc,e4]
        · simp only [ref,eq,List.append_assoc,e5,e2]
  obtain ⟨n,hn,o,_,comp,dest,_,eq⟩ := aux
  constructor
  · simp [emit,comp,eq]
  · rw [eq,chunks g o _ _ dest]
    exact (h.2 n hn).1
#print axioms sound
end Synth
