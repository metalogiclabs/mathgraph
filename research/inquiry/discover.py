"""Synthesize alternatives and probe words from two finite grammars.
No case labels, domain dispatch, supplied alternative list or probe menu."""
from engine import solve
from itertools import combinations, product

def words(alphabet,depth):
    for length in range(1,depth+1):
        for letters in product(alphabet,repeat=length):
            yield ''.join(letters)

def discover(base,width,read,decide,alphabet="01",depth=4):
    # Only the nominal observation at each primitive is given by the prior.
    prior={x:read(base,x) for x in alphabet}
    worlds=[]
    for k in range(width+1):
        for changes in combinations(range(width),k):
            candidate=base ^ sum(1<<i for i in changes)
            if all(read(candidate,x)==y for x,y in prior.items()):
                worlds.append(candidate)
    goals={w:decide(w) for w in worlds}
    probes=list(words(alphabet,depth))
    table={p:{w:read(w,p) for w in worlds} for p in probes}
    # Only genuinely splitting probes are useful. Retain the cheapest
    # representative for each partition, even if answer names differ.
    beliefs=[tuple(worlds)]
    ids={beliefs[0]:0}
    graph=[];menus=[]
    for B in beliefs:
        actions=sorted(set(goals[w] for w in B))
        edges=[];menu=[];seen=set()
        if len(actions)>1:
            for p in probes:
                groups={}
                for w in B:groups.setdefault(table[p][w],[]).append(w)
                partition=tuple(tuple(g) for g in groups.values())
                if len(partition)==1 or partition in seen:continue
                seen.add(partition)
                children={}
                for value,g in groups.items():
                    key=tuple(g)
                    if key not in ids:
                        ids[key]=len(beliefs);beliefs.append(key)
                    children[value]=ids[key]
                menu.append([p,children])
                edges.append([len(p),list(children.values())])
        menus.append(menu);graph.append([actions if len(actions)==1 else [],edges])
    solution=solve(graph)
    conflict=next((w for w in worlds if goals[w]!=goals[base]),None)
    twin=next(([a,b] for a,b in combinations(worlds,2) if goals[a]!=goals[b]
               and all(row[a]==row[b] for row in table.values())),None)
    assert (twin is not None)==(solution[0] is None)
    return dict(worlds=worlds,conflict=conflict,twin=twin,beliefs=beliefs,
                graph=graph,menus=menus,solution=solution)
