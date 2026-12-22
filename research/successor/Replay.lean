import Std
namespace Cold

-- false takes a difference, true takes an exact quotient.
def step (op : Bool) (x y : Nat) := if op then x * y else x + y

def reduce (op : Bool) (x y : Nat) : Option Nat :=
  let r := if op then y / x else y - x
  if (op && x == 0) || step op x r != y then none else some r

theorem reversible (op : Bool) (x y r : Nat) (h : reduce op x y = some r) :
    step op x r = y := by
  cases op <;> simp [reduce] at h <;> grind

def next : List Bool → List Nat → Option Nat
  | [], xs => if xs.length ≥ 3 && xs.all (· == xs.headD 0)
              then some (xs.headD 0) else none
  | op :: tail, xs => do
    let ys ← (xs.zip xs.tail).mapM fun p => reduce op p.1 p.2
    let r ← next tail ys
    return step op (xs.getLast?.getD 0) r

def learn (rules : List (List Bool)) (xs : List Nat) :=
  rules.findSome? (fun rule => next rule xs)

def forecast (rules : List (List Bool)) : Nat → List Nat → Option (List Nat)
  | 0, _ => some []
  | n+1, xs => do
    let y ← learn rules xs
    let rest ← forecast rules n (xs ++ [y])
    return y :: rest

#print axioms reversible
end Cold
