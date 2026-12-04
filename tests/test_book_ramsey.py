from itertools import combinations
from pysat.solvers import Solver
from scripts.search_book_ramsey import build,check_book,goodman_cost


def rows_from_bits(n,bits):
    rows=[0]*n
    for i,(u,v) in enumerate(combinations(range(n),2)):
        if bits>>i&1:rows[u]|=1<<v;rows[v]|=1<<u
    return rows


def test_book_encoding_and_degree_filter_on_every_five_vertex_graph():
    for r,s in [(1,1),(1,2),(2,2),(2,3),(3,3)]:
        cnf,edges,_=build(5,r,s,degree_filter=False)
        filtered,_,_=build(5,r,s,degree_filter=True)
        with Solver(name='cadical195',bootstrap_with=cnf) as plain,Solver(name='cadical195',bootstrap_with=filtered) as refined:
            for bits in range(1024):
                rows=rows_from_bits(5,bits)
                assumptions=[v if rows[u]>>w&1 else -v for (u,w),v in edges.items()]
                expected=not check_book(rows,r,s)
                assert plain.solve(assumptions=assumptions)==expected
                assert refined.solve(assumptions=assumptions)==expected
                if expected:assert sum(goodman_cost(5,r,s,x.bit_count()) for x in rows)<=0


def test_published_target_degree_domain_is_derived_not_assumed():
    n,r,s=37,7,11;cs=[goodman_cost(n,r,s,d) for d in range(n)]
    allowed=[d for d,c in enumerate(cs) if c+(n-1)*min(cs)<=0]
    assert allowed==list(range(14,21))
    assert [d for d in allowed if cs[d]<=0]==[17,18]


def test_minimum_vertex_relabeling_and_local_balance_do_not_exclude_valid_graphs():
    for r,s in [(1,1),(1,2),(2,2),(2,3),(3,3)]:
        cases={d:build(5,r,s,minimum_degree=d) for d in range(5)}
        solvers={d:Solver(name='cadical195',bootstrap_with=case[0]) for d,case in cases.items()}
        try:
            for bits in range(1024):
                rows=rows_from_bits(5,bits)
                if check_book(rows,r,s):continue
                v=min(range(5),key=lambda u:rows[u].bit_count());degree=rows[v].bit_count()
                neighbors=[u for u in range(5) if rows[v]>>u&1]
                remaining=[u for u in range(5) if u!=v and u not in neighbors]
                order=[v]+neighbors+remaining
                edges=cases[degree][1]
                assumptions=[var if rows[order[u]]>>order[w]&1 else -var for (u,w),var in edges.items()]
                assert solvers[degree].solve(assumptions=assumptions)
        finally:
            for solver in solvers.values():solver.delete()
