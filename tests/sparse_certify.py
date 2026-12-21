import json,itertools,sys
from pathlib import Path
def word(w):
    return '['+','.join(str(int(s) if s in "01" else "abc".index(s)) for s in w)+']'
def machine(name,r):
    states=r['model']['states']
    n=len(states)
    s=f'def {name} : Step {n} := fun q a => match q.val, a.val with\n'
    for i,state in enumerate(states):
        for j,c in enumerate('abc'):
            t,y=state['step'][c]
            s+=f'  | {i}, {j} => ({t}, {word(y)})\n'
    s+='  | _, _ => (0, [])\n'
    s+=f'def {name}Suite : List Word := ['+','.join(map(word,r['experiments']))+']\n'
    return s
template=Path(sys.argv[1]).read_text()
def result(name):
    return json.loads(Path(name+'.json').read_text())[0]
recent=machine('recent',result('unique_justseen'))
history=machine('history',result('unique_everseen'))
assert recent+history in template
assert machine('history',result('unique'))==history
assert result('duplicated')['experiments']==['abc']
out=template.split('end Sparse')[0]
out+=machine('duplicate',result('duplicated'))
out+=template[template.index('theorem historyUpper'):template.index('theorem recentLower')].replace('history','duplicate')
out+=template[template.index('theorem historyLower'):template.index('theorem recentCost')].replace('history','duplicate')
out+=template[template.index('theorem historyCost'):template.index('#print axioms')].replace('history','duplicate')
out+='#print axioms duplicateUpper\n#print axioms duplicateLower\n#print axioms duplicateCost\nend Sparse\n'
Path('Complete.lean').write_text(out)
