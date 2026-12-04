"""Exploratory label-invariant reuse after the frozen pilot; not preregistered.

Enumerate every coloring consistent with each training certificate's signed
edge support, retaining verified Ramsey cores. Match them to target inputs by
an explicit isomorphism and recheck every supported clause under that mapping.
No target SAT result is read to construct the mapping or prediction.
"""
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
import argparse,itertools,json,sys,time
import networkx as nx
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mathgraph.ramsey_extensions import decode_graph6,clique_masks,complement,extension_clauses


def nx_graph(rows):
    g=nx.Graph();g.add_nodes_from(range(len(rows)))
    g.add_edges_from((u,v) for u in range(len(rows)) for v in range(u+1,len(rows)) if rows[u]>>v&1)
    return g


def key(g):
    return nx.weisfeiler_lehman_graph_hash(g)


def map_support(support, mapping, flip=False):
    transformed = set()
    for clause in support:
        mapped = [(-1 if lit < 0 else 1) * (-1 if flip else 1)
                  * (mapping[abs(lit) - 1] + 1) for lit in clause]
        transformed.add(tuple(sorted(mapped, key=abs)))
    return transformed


def main():
    p=argparse.ArgumentParser();p.add_argument('--corpus',type=Path,required=True);p.add_argument('--results',type=Path,required=True)
    a=p.parse_args(); started=time.perf_counter()
    raw=a.corpus.read_bytes().splitlines()
    protocol=json.loads((a.results/'protocol.json').read_text())
    assert sha256(a.corpus.read_bytes()).hexdigest()==protocol['corpus_sha256']
    rules=json.loads((a.results/'frozen-rules.json').read_text())
    catalog=defaultdict(list)
    for i,line in enumerate(raw):
        g=nx_graph(decode_graph6(line))
        for flip,graph in [(False,g),(True,nx.complement(g))]:catalog[key(graph)].append((i,flip,graph))
    covered=set(); hits={}; families=[]; unknown=[]; maximum_free=0
    for r in rules:
        if r['source_id'].endswith('-color-complement'):continue
        source=int(r['source_id']);rows=decode_graph6(raw[source]);n=len(rows)
        used={tuple(sorted(pair)) for c in r['support'] for pair in itertools.combinations([abs(x)-1 for x in c],2)}
        free=sorted(set(itertools.combinations(range(n),2))-used)
        maximum_free=max(maximum_free,len(free)); assert len(free)<=10
        family={'source':source,'support_edges':len(used),'free_edges':free,'colorings':1<<len(free),'valid_colorings':0,'matching_catalogue_rows':[]}
        for choice in range(1<<len(free)):
            variant=list(rows)
            for j,(u,v) in enumerate(free):
                if choice>>j&1:variant[u]^=1<<v;variant[v]^=1<<u
            variant=tuple(variant)
            if clique_masks(variant,5) or clique_masks(complement(variant),5):continue
            family['valid_colorings']+=1
            g=nx_graph(variant);matched=False
            for target,flip,h in catalog[key(g)]:
                matcher=nx.algorithms.isomorphism.GraphMatcher(g,h)
                if not matcher.is_isomorphic():continue
                mapping=matcher.mapping
                target_clauses=set(extension_clauses(decode_graph6(raw[target])))
                transformed = map_support(r['support'], mapping, flip)
                assert transformed.issubset(target_clauses)
                matched=True;covered.add(target);family['matching_catalogue_rows'].append(target)
                if target in protocol['heldout_rows'] and str(target) not in hits:
                    hits[str(target)]={'training_source':source,'color_complement':flip,'free_edge_choice':choice,'mapping':mapping}
            if not matched:
                # A new verified valid graph is only a candidate scientific
                # discovery until independent encoding and novelty checks.
                unknown.append({'source':source,'choice':choice,'rows':list(variant)})
        family['matching_catalogue_rows']=sorted(set(family['matching_catalogue_rows']))
        families.append(family)
    out={'classification':'EXPLORATORY_AFTER_FROZEN_ZERO_HIT_RESULT','elapsed_s':time.perf_counter()-started,
         'families':families,'heldout_support_hits':hits,'covered_catalogue_rows':sorted(covered),
         'candidate_uncatalogued_valid_colorings':unknown,'maximum_free_edges':maximum_free,
         'global_R55':'UNKNOWN','unique_MathGraph_advantage':'UNKNOWN',
         'basis':'Only fixed training rules and target input graphs; target SAT labels not consumed'}
    (a.results/'support-orbit-exploration.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({k:out[k] for k in ['classification','elapsed_s','covered_catalogue_rows','maximum_free_edges']},indent=2))
    print('heldout hits',len(hits),'uncatalogued candidates',len(unknown),flush=True)


if __name__=='__main__':main()
