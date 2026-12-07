import Std

namespace FrozenContract

def PreservesEveryCounter (f : Nat → Nat) : Prop := ∀ n : Nat, f n = n

end FrozenContract
