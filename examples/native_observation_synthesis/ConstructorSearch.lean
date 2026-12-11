import LeanLLVM

open LeanLLVM

structure Certified where
  pass : Pass
  proof : pass.SoundCompleting
  lineage : List String

def Certified.then (a b : Certified) : Certified :=
  ⟨a.pass.comp b.pass, Pass.comp_soundCompleting a.proof b.proof, a.lineage ++ b.lineage⟩

def seeds : List Certified :=
  [⟨constantPropagation, ⟨constantPropagation_sound, constantPropagation_preservesCompletion⟩, ["constprop"]⟩,
   ⟨branchFolding, ⟨branchFolding_sound, branchFolding_preservesCompletion⟩, ["foldbr"]⟩,
   ⟨strengthReduction, ⟨strengthReduction_sound, strengthReduction_preservesCompletion⟩, ["strength"]⟩]

def identity : Certified := ⟨Pass.id, Pass.id_soundCompleting, []⟩

def candidates (alphabet : List Certified) : Nat → List Certified
  | 0 => [identity]
  | n+1 => (candidates alphabet n).flatMap fun a => alphabet.map fun b => a.then b

def residual (f : Function) : Nat :=
  let s := f.render
  (s.splitOn "br i1").length - 1 + ((s.splitOn "mul ").length - 1)

def choose (f : Function) (alphabet : List Certified) : Certified × Nat :=
  let pool := (List.range 4).flatMap (candidates alphabet)
  let best := pool.foldl (fun a b =>
    if residual (b.pass.run f) < residual (a.pass.run f) then b else a) identity
  (best, pool.length)

theorem selected_admitted (f : Function) (alphabet : List Certified) :
    (choose f alphabet).1.pass.SoundCompleting :=
  (choose f alphabet).1.proof

#print axioms selected_admitted

def main (args : List String) : IO UInt32 := do
  let mut inherited := seeds
  for path in args do
    let src ← IO.FS.readFile path
    let m ← match parseModule src with
      | .ok m => pure m
      | .error e => throw (IO.userError e)
    for f in m.functions do
      unless f.wf do throw (IO.userError "invalid function")
      let t0 ← IO.monoNanosNow
      let (fresh, nf) := choose f seeds
      let freshScore := residual (fresh.pass.run f)
      let t1 ← IO.monoNanosNow
      let (warm, nw) := choose f inherited
      let warmScore := residual (warm.pass.run f)
      let t2 ← IO.monoNanosNow
      IO.println s!"fixture={path} function={f.name} before={residual f} fresh={freshScore} inherited={warmScore} fresh_candidates={nf} inherited_candidates={nw} fresh_ns={t1-t0} inherited_ns={t2-t1} fresh_lineage={fresh.lineage} inherited_lineage={warm.lineage}"
      if warmScore > freshScore then throw (IO.userError "inheritance regression")
      if warmScore < residual f && !inherited.any (fun c => c.lineage == warm.lineage) then
        inherited := inherited ++ [warm]
  return 0
