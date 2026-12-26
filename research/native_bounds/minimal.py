from pathlib import Path
import json

def words(xs):
    return str([[c=='1' for c in x] for x in xs]).lower()

print('import Cases\nimport Minimum\nopen Native\nset_option maxHeartbeats 4000000\nset_option maxRecDepth 8000')
for i,_ in enumerate(json.loads(Path('out/rows.json').read_text())):
    m=json.loads(Path(f'out/{i}.json').read_text())['rounds'][-1]
    n=len(m['T'])
    print(f"""namespace Case{i}
def prefixes : List Word := {words(m['R'])}
def suffixes : List Word := {words(m['W'])}
theorem least {{S : Type}} (t : S → Bool → S) (s : S) (f : S → Bool)
    (h : ∀ w : Word, observe p (trace p 0 w) = some (f (w.foldl t s)))
    (states : List S) (cover : ∀ w : Word, w.foldl t s ∈ states) :
    {n} ≤ states.length :=
  lower p m r valid prefixes suffixes (by decide) t s f h states cover
theorem size (w : Word) : w.foldl m.go 0 < {n} :=
  upper p m r valid {n} (by decide) w
#print axioms least
end Case{i}""")
