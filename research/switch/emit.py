from pathlib import Path
import json
lines=['import Bridge','open Switch','set_option maxRecDepth 4096','set_option maxHeartbeats 12000000']
i=0
for folder in (Path('.'),Path('second')):
    gs=json.load(open(folder/'graphs.json'))
    for name,rows in json.load(open(folder/'predictions.json')).items():
        g=gs[name]
        K=sorted(g)
        edges=[sum(1<<K.index(b) for b in g[k][2]) for k in K]
        ends=sum(1<<K.index(k) for k in K if g[k][1])
        lines.append(f'def edges{i} : List Nat := {edges}')
        j=i
        for r in rows:
            a,b=r['blocks'][0],r['blocks'][-1]
            def enc(w):return [K.index(x) for x in w]
            s,l,t=[str(x).lower() for x in (r['start'],r['loop'],a!=b)]
            lines.extend([f'def e{i} : Slice := ⟨edges{j},{ends},{enc(r["core"])},{enc(a)},{enc(b)}⟩',
             f'theorem cert{i} : valid e{i} {s} {l} {t} := by decide +kernel',
             f'theorem model{i} : choose {s} {l} {t} = Family.{r["family"]} := rfl'])
            i+=1
lines.append(f'#print axioms cert{i-1}')
Path('Instances.lean').write_text('\n'.join(lines)+'\n')
print(i,'instances')
