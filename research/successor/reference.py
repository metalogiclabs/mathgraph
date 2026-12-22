import json
from pathlib import Path
from mathgraph_check.recursive import fit
from mathgraph_check.recursive_vm import evaluate

old = json.loads(Path('../recursive/predictions.json').read_text())
rows = json.loads(Path('forecast.json').read_text())['rows']
results = [None]*len(rows)
out = []
for stage in old:
    for i,row in enumerate(rows):
        if results[i] is not None:
            continue
        model = fit(stage['schema'],row)
        if model:
            try:
                results[i] = list(map(str,evaluate(model,14)[10:]))
            except ZeroDivisionError:
                pass
    out.append(results.copy())
print(json.dumps(out))
