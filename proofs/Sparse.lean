import Init
namespace Sparse
abbrev Letter := Fin 3
abbrev Word := List Letter
abbrev Step (n : Nat) := Fin n → Letter → Fin n × Word
variable {n : Nat}
def run (f : Step n) (q : Fin n) : Word → Word
  | [] => []
  | a :: w => (f q a).2 ++ run f (f q a).1 w
def separates (f : Step n) (xs : List Word) : Prop :=
  ∀ i j : Fin n, i ≠ j → ∃ w ∈ xs, run f i w ≠ run f j w
def test (f : Step n) (xs : List Word) : Prop :=
  ∀ i j : Fin n, i ≠ j → xs.any (fun w => run f i w != run f j w) = true
theorem checked {f : Step n} {xs} (h : test f xs) : separates f xs := by
  intro i j hij
  obtain ⟨w, hw, he⟩ := List.any_eq_true.mp (h i j hij)
  exact ⟨w, hw, by simpa using he⟩
set_option maxHeartbeats 4000000
set_option maxRecDepth 8000
def recent : Step 4 := fun q a => match q.val, a.val with
  | 0, 0 => (1, [0])
  | 0, 1 => (2, [1])
  | 0, 2 => (3, [2])
  | 1, 0 => (1, [])
  | 1, 1 => (2, [1])
  | 1, 2 => (3, [2])
  | 2, 0 => (1, [0])
  | 2, 1 => (2, [])
  | 2, 2 => (3, [2])
  | 3, 0 => (1, [0])
  | 3, 1 => (2, [1])
  | 3, 2 => (3, [])
  | _, _ => (0, [])
def recentSuite : List Word := [[0],[1],[2]]
def history : Step 8 := fun q a => match q.val, a.val with
  | 0, 0 => (1, [0])
  | 0, 1 => (2, [1])
  | 0, 2 => (3, [2])
  | 1, 0 => (1, [])
  | 1, 1 => (4, [1])
  | 1, 2 => (5, [2])
  | 2, 0 => (4, [0])
  | 2, 1 => (2, [])
  | 2, 2 => (6, [2])
  | 3, 0 => (5, [0])
  | 3, 1 => (6, [1])
  | 3, 2 => (3, [])
  | 4, 0 => (4, [])
  | 4, 1 => (4, [])
  | 4, 2 => (7, [2])
  | 5, 0 => (5, [])
  | 5, 1 => (7, [1])
  | 5, 2 => (5, [])
  | 6, 0 => (7, [0])
  | 6, 1 => (6, [])
  | 6, 2 => (6, [])
  | 7, 0 => (7, [])
  | 7, 1 => (7, [])
  | 7, 2 => (7, [])
  | _, _ => (0, [])
def historySuite : List Word := [[0,1,2]]
theorem recentUpper : separates recent recentSuite := by
  apply checked
  unfold test
  decide +kernel
theorem historyUpper : separates history historySuite := by
  apply checked
  unfold test
  decide +kernel

theorem recentLower (xs : List Word) (h : separates recent xs) : 3 ≤ xs.length := by
  have need (a : Letter) : some a ∈ xs.map List.head? := by
    let j : Fin 4 := ⟨a.val+1, by omega⟩
    obtain ⟨w, hw, ne⟩ := h 0 j (by simp [j])
    cases w with
    | nil => exact (ne rfl).elim
    | cons b w =>
      have prop : ∀ c d : Letter, c ≠ d →
          recent 0 d = recent ⟨c.val+1, by omega⟩ d := by decide +kernel
      have e : a = b := by
        apply Decidable.byContradiction
        intro hn
        apply ne
        simp only [run, prop a b hn, j]
      exact List.mem_map.mpr ⟨_, hw, by simp [e]⟩
  have ha := need 0
  have hb := need 1
  have hc := need 2
  let ys := xs.map List.head?
  have small : ∀ zs : List (Option Letter), some 0 ∈ zs → some 1 ∈ zs →
      some 2 ∈ zs → 3 ≤ zs.length := by
    intro zs h0 h1 h2
    match zs with
    | [] => contradiction
    | [_] => simp only [List.mem_singleton] at h0 h1 h2; grind
    | [_,_] => simp only [List.mem_cons, List.not_mem_nil, or_false] at h0 h1 h2; grind
    | _::_::_::_ => simp
  simpa [ys] using small ys ha hb hc

theorem historyLower (xs : List Word) (h : separates history xs) : 1 ≤ xs.length := by
  obtain ⟨w, hw, _⟩ := h 0 1 (by decide)
  cases xs with
  | nil => contradiction
  | cons => simp
theorem recentCost (xs : List Word) (h : separates recent xs) :
    3 ≤ xs.flatten.length := by
  have h' : separates recent (xs.filter (fun w => !w.isEmpty)) := by
    intro i j hij
    obtain ⟨w,hw,ne⟩ := h i j hij
    exact ⟨w,List.mem_filter.mpr ⟨hw, by cases w <;> simp_all [run]⟩,ne⟩
  apply Nat.le_trans (recentLower _ h')
  clear h h'
  induction xs with
  | nil => simp
  | cons w ws ih =>
    cases w <;> simp [List.filter] at * <;> omega

theorem historyCost (w : Word) (h : separates history [w]) : 3 ≤ w.length := by
  have b : ∀ i j : Fin 8, i ≠ j → run history i w ≠ run history j w := by
    intro i j ij
    simpa using h i j ij
  clear h
  have small : ∀ x y : Letter, ¬ (∀ i j : Fin 8, i ≠ j →
      run history i [x,y] ≠ run history j [x,y]) := by decide +kernel
  have tiny : ∀ x : Letter, ¬ (∀ i j : Fin 8, i ≠ j →
      run history i [x] ≠ run history j [x]) := by decide +kernel
  match w with
  | [] => exact (b 0 1 (by decide) rfl).elim
  | [x] => exact (tiny x b).elim
  | [x,y] => exact (small x y b).elim
  | _::_::_::_ => simp
#print axioms recentUpper
#print axioms recentLower
#print axioms historyUpper
#print axioms historyLower
#print axioms recentCost
#print axioms historyCost
end Sparse
