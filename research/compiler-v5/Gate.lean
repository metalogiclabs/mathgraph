import Stop
namespace V5
-- Prices are total historical nanoseconds across all cases reaching a prefix.
inductive Menu where
  | last (direct full : Nat)
  | node (direct full field fee : Nat) (left right : Menu)

inductive Gate where
  | done (full : Bool)
  | ask (field : Nat) (left right : Gate)
  deriving DecidableEq

def observe : Gate → List Bool → Nat
  | .done b, _ => if b then 1 else 0
  | .ask i _ _, [] => i + 2
  | .ask _ l r, b :: bs => observe (if b then r else l) bs

-- A history can be merged iff no finite answer sequence distinguishes
-- the next paid field or the terminal action.
theorem exact_quotient (p q : Gate) :
    (∀ w, observe p w = observe q w) ↔ p = q := by
  refine ⟨?_, by rintro rfl w; rfl⟩
  induction p generalizing q with
  | done b =>
    intro h
    have e := h []
    cases q with
    | done c => cases b <;> cases c <;> simp_all [observe]
    | ask j a d => cases b <;> simp [observe] at e <;> omega
  | ask i l r hl hr =>
    intro h
    have e := h []
    cases q with
    | done b => cases b <;> simp [observe] at e <;> omega
    | ask j a d =>
      have ij : i = j := by simpa [observe] using e
      have la : l = a := hl a (fun w => by simpa [observe] using h (false :: w))
      have rd : r = d := hr d (fun w => by simpa [observe] using h (true :: w))
      rw [ij,la,rd]

theorem necessary {S : Type} (encode : Gate → S) (decode : S → List Bool → Nat)
    (ok : ∀ p w, decode (encode p) w = observe p w) {p q : Gate}
    (eq : encode p = encode q) : p = q := by
  apply (exact_quotient p q).mp
  intro w
  rw [← ok, ← ok, eq]

def reduce : Menu → Inquiry.Tree
  | .last d f => .leaf (min d f)
  | .node d f _ c a b => .step (min d f) c (reduce a) (reduce b)

def price : Menu → Gate → Nat
  | .last d f, .done k => if k then f else d
  | .last d _, .ask .. => d
  | .node d f _ _ _ _, .done k => if k then f else d
  | .node d _ i c a b, .ask j l r =>
      if i = j then c + price a l + price b r else d

def project : Gate → Inquiry.Policy
  | .done _ => .stop
  | .ask _ a b => .buy (project a) (project b)

def legal : Menu → Gate → Prop
  | _, .done _ => True
  | .last .., .ask .. => False
  | .node _ _ i _ a b, .ask j l r => i = j ∧ legal a l ∧ legal b r

theorem bound (m : Menu) (g : Gate) (h : legal m g) :
    Inquiry.cost (reduce m) (project g) ≤ price m g := by
  induction m generalizing g with
  | last d f =>
    cases g with
    | done k => cases k <;> simp [reduce,project,price,Inquiry.cost] <;> omega
    | ask j l r => simp [legal] at h
  | node d f i c a b ha hb =>
    cases g with
    | done k => cases k <;> simp [reduce,project,price,Inquiry.cost] <;> omega
    | ask j l r =>
      simp only [legal] at h
      have x := ha l h.2.1
      have y := hb r h.2.2
      simp only [price,if_pos h.1,reduce,project,Inquiry.cost]
      omega

theorem optimal (m : Menu) (g : Gate)
    (cert : price m g = Inquiry.value (reduce m)) :
    ∀ q, legal m q → price m g ≤ price m q := by
  intro q h
  rw [cert]
  exact Nat.le_trans (Inquiry.optimal _ _) (bound m q h)
end V5
#print axioms V5.necessary
#print axioms V5.optimal
