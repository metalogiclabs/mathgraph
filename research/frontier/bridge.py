import json
from pathlib import Path
rows=json.loads(Path('predictions.json').read_text())
lines=['import Bytes','set_option maxRecDepth 8192','set_option maxHeartbeats 8000000']
for i,p in enumerate(sorted(rows)):
    r=rows[p]
    assert r['status']=='CANDIDATE'
    lines.append(f'def masks{i} : List Nat := {r["masks"]}')
    lines.append(f'theorem span{i} : spans masks{i} a{i} = true := by decide +kernel')
    lines.append(f'theorem safe{i} (input : List (Fin 127)) : ∃ v ∈ w{i}, ∀ t : Frontier.Word, Frontier.run {r["stars"]} (input.map (fun j => masks{i}[j.val]!) ++ t) = Frontier.run {r["stars"]} (v ++ t) := allBytes _ _ _ _ complete{i} span{i} input')
lines.append('#print axioms safe0')
Path('Bridge.lean').write_text('\n'.join(lines)+'\n')
