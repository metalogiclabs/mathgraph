import L4YAML.Scanner.IndexedDispatch
import L4YAML.Parser.Composition
import L4YAML.Parser.IndexedComposition
open L4YAML L4YAML.TokenParser
def main : IO Unit := do
  let h ← IO.getStdin
  repeat
    let l ← h.getLine
    if l.isEmpty then break
    let s := String.ofList (((l.trimAscii.toString.splitOn ",").filter (· != "")).map fun v => Char.ofNat v.toNat!)
    IO.println s!"{(Scanner.scanFiltered s).isOk} {(parseYaml s).isOk} {(Indexed.parseYamlIx s).isOk}"
