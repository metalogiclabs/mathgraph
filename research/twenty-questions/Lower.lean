import Verify
namespace Bound
def data := include_str "dag.csv"
def routes := include_str "hard.csv"
theorem checked : ([],10,17) ∈ build data routes ∧ ([],11,20) ∈ build data routes := by
 native_decide
theorem ten : Hard 10 [] 17 := build_ok _ _ _ checked.1
theorem eleven : Hard 11 [] 20 := build_ok _ _ _ checked.2
#print axioms ten
#print axioms eleven
end Bound
