import Std
namespace Discovery
-- If a competing world is consistent with every possible reading,
-- no finite adaptive sequence can give different correct answers.
variable {W P O A : Type}
inductive Tree (P O A : Type) where
 | done (a : A)
 | ask (p : P) (next : O → Tree P O A)
def run (read : W → P → O) (w : W) : Tree P O A → A
 | .done a => a
 | .ask p next => run read w (next (read w p))

theorem indistinguishable (read : W → P → O) (x y : W)
    (same : ∀ p, read x p = read y p) (t : Tree P O A) :
    run read x t = run read y t := by
  induction t with
  | done => rfl
  | ask p next ih =>
    simp only [run, same p]
    exact ih _

theorem noDecoder (read : W → P → O) (goal : W → A) (x y : W)
    (same : ∀ p, read x p = read y p) (different : goal x ≠ goal y) :
    ¬ ∃ t, ∀ w, run read w t = goal w := by
  rintro ⟨t,h⟩
  exact different ((h x).symm.trans ((indistinguishable read x y same t).trans (h y)))
#print axioms noDecoder
end Discovery
