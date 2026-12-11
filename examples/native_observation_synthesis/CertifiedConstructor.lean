import LeanLLVM.Pipeline

namespace MathGraph
open LeanLLVM

/-- Admission requires both refinement and preservation of defined completion. -/
structure Constructor where
  pass : Pass
  certificate : pass.SoundCompleting

def Constructor.compose (a b : Constructor) : Constructor :=
  ⟨a.pass.comp b.pass, Pass.comp_soundCompleting a.certificate b.certificate⟩

def seedConstant : Constructor :=
  ⟨constantPropagation, ⟨constantPropagation_sound, constantPropagation_preservesCompletion⟩⟩

def seedBranch : Constructor :=
  ⟨branchFolding, ⟨branchFolding_sound, branchFolding_preservesCompletion⟩⟩

def seedStrength : Constructor :=
  ⟨strengthReduction, ⟨strengthReduction_sound, strengthReduction_preservesCompletion⟩⟩

-- Composition is executable and closed under the independent admission boundary.
def generation1 := seedConstant.compose seedBranch
def generation2 := generation1.compose seedStrength
def generation3 := generation2.compose generation1

theorem generation3_admitted : generation3.pass.SoundCompleting :=
  generation3.certificate

#print axioms generation3_admitted

end MathGraph
