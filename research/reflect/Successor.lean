import Law
namespace Reflect
-- A typed model of the emitted arithmetic programs. The VM additionally folds constants.
inductive Term where
  | z | x | y
  | lit (n : Rat)
  | sub (a b : Term)
  | mul (a b : Term)
  | div (a b : Term)
open Term
def ev (i j k : Rat) : Term → Rat
  | z => i
  | x => j
  | y => k
  | lit n => n
  | sub a b => ev i j k a - ev i j k b
  | mul a b => ev i j k a * ev i j k b
  | div a b => ev i j k a / ev i j k b
def bind (i j k : Term) : Term → Term
  | z => i
  | x => j
  | y => k
  | lit n => lit n
  | sub a b => sub (bind i j k a) (bind i j k b)
  | mul a b => mul (bind i j k a) (bind i j k b)
  | div a b => div (bind i j k a) (bind i j k b)

theorem substitute (i j k : Term) (u v w : Rat) (e : Term) :
    ev u v w (bind i j k e) = ev (ev u v w i) (ev u v w j) (ev u v w k) e := by
  induction e <;> simp_all only [ev,bind]

abbrev Code := Term × Term
def view (p : Code) : State := ⟨fun t => ev t 0 0 p.1, fun t => ev t 0 0 p.2⟩
def atKey (e t : Term) := bind t (lit 0) (lit 0) e

-- Exact shapes found in rules.json.
def generator (p : Code) : Code :=
  (sub (atKey p.1 z) (mul (atKey p.2 z)
    (div (sub (atKey p.1 x) y) (atKey p.2 x))), mul (atKey p.2 z) (sub z x))

def emit (p : Code) (u v : Rat) : Code :=
  (bind z (lit u) (lit v) (generator p).1, bind z (lit u) (lit v) (generator p).2)

theorem correct (p : Code) (u v : Rat) :
    view (emit p u v) = teach (view p) u v := by
  simp only [view,emit,generator,atKey,teach,substitute,ev]

theorem chain (p : Code) (f : F) (xs : List Rat) :
    view (xs.foldl (fun q t => emit q t (f t)) p) =
    xs.foldl (fun s t => teach s t (f t)) (view p) := by
  induction xs generalizing p with
  | nil => rfl
  | cons t ts ih => rw [List.foldl_cons,ih,correct,List.foldl_cons]

theorem cold (cs xs : List Rat) (size : cs.length = xs.length) (h : xs.Nodup) :
    ∀ t, (view (xs.foldl (fun q a => emit q a (poly cs a)) (lit 0,lit 1))).p t = poly cs t := by
  rw [chain]
  exact fromSeed cs xs size h
#print axioms correct
#print axioms cold
end Reflect
