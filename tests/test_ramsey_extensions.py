from itertools import combinations
import random
import pytest
from pysat.solvers import Solver
from mathgraph.ramsey_extensions import (Obstruction, bounded_cnf, decode_graph6,
    defect, extension_clauses, mathgraph_manifest, reference_clauses, reference_defects)


def graph(n, bits):
    rows=[0]*n
    for i,(u,v) in enumerate(combinations(range(n),2)):
        if bits>>i&1:
            rows[u]|=1<<v; rows[v]|=1<<u
    return tuple(rows)


def test_two_encoders_and_actual_cliques_agree_exhaustively():
    # All 1,024 labelled five-vertex graphs and all 32 extension vectors.
    for bits in range(1<<10):
        rows=graph(5,bits)
        clauses=extension_clauses(rows)
        assert clauses==reference_clauses(rows)
        for vector in range(32):
            assert defect(clauses,vector)==len(reference_defects(rows,vector))


def test_sat_cardinality_matches_exhaustive_optimization():
    rng=random.Random(20261205)
    for _ in range(24):
        rows=graph(6,rng.getrandbits(15))
        clauses=extension_clauses(rows,3,3)
        optimum=min(defect(clauses,x) for x in range(64))
        for bound in range(3):
            with Solver(name='cadical195',bootstrap_with=bounded_cnf(clauses,6,bound)) as solver:
                assert solver.solve()==(optimum<=bound)


def test_reuse_requires_every_support_and_checked_evidence():
    support=frozenset({(1,),(-1,)})
    rule=Obstruction(support,0,'source','abc',True)
    assert rule.applies(((1,),(-1,),(2,)),0)
    assert not rule.applies(((1,),(2,)),0)
    assert not rule.applies(((1,),(-1,)),1)
    assert not Obstruction(support,0,'source','abc',False).applies(tuple(support),0)
    assert not Obstruction(frozenset(),0,'source','abc',True).applies(tuple(support),0)


def test_unknown_and_unchecked_results_cannot_populate_mathgraph():
    for status in ('UNKNOWN','UNSAT','SAT_CHECKED'):
        with pytest.raises(ValueError):
            mathgraph_manifest({'status':status},'hash',0,'contract','url')


def test_graph6_rejects_truncation_and_padding():
    assert decode_graph6(b'A_')==(2,1)
    for raw in (b'',b'A',b'Aa',b'~'):
        with pytest.raises(ValueError):decode_graph6(raw)


def test_permutations_and_color_complements_preserve_support_semantics():
    from scripts.explore_ramsey_support_orbits import map_support
    from mathgraph.ramsey_extensions import complement
    rng=random.Random(179)
    for _ in range(32):
        rows=graph(6,rng.getrandbits(15))
        permutation=list(range(6));rng.shuffle(permutation)
        mapping=dict(enumerate(permutation));relabeled=[0]*6
        for u in range(6):
            for v in range(6):
                if rows[u]>>v&1:relabeled[mapping[u]]|=1<<mapping[v]
        source=extension_clauses(rows,3,3)
        assert map_support(source,mapping)==set(extension_clauses(tuple(relabeled),3,3))
        assert map_support(source,mapping,True)==set(extension_clauses(complement(tuple(relabeled)),3,3))
