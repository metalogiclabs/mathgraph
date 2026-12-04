"""Run the frozen real-corpus Ramsey feasibility experiment."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mathgraph.ramsey_extensions import (Obstruction, clique_masks, complement,
    decode_graph6, digest, extension_clauses, reference_clauses, reference_defects,
    mathgraph_manifest, solve_checked)

PIN = "067902e853d87b49bcef0d1d4c0e3bbadd238ee18bc65341b079a3ca4780eccb"
SOURCE = "https://users.cecs.anu.edu.au/~bdm/data/r55_42some.g6"


def task(args):
    row, raw, out, solver, checker, contract_hash = args
    started = time.perf_counter()
    rows = decode_graph6(raw)
    clauses = extension_clauses(rows)
    assert clauses == reference_clauses(rows), f"encoder mismatch {row}"
    import networkx as nx
    graph = nx.from_graph6_bytes(raw)
    assert all(set(graph[v]) == {u for u in range(len(rows)) if rows[v] >> u & 1} for v in graph)
    assert max(map(len, nx.find_cliques(graph))) < 5
    assert max(map(len, nx.find_cliques(nx.complement(graph)))) < 5
    audit_s = time.perf_counter() - started
    directory = Path(out) / f"row-{row:03d}"
    result = solve_checked(clauses, len(rows), 2, directory, solver, checker)
    result.update(row=row, graph_sha256=sha256(raw).hexdigest(), audit_s=audit_s)
    if result['status'] == 'SAT_CHECKED':
        witnesses = reference_defects(rows, result['red_neighbours'])
        assert len(witnesses) == result['defect'] <= 2
        result['new_monochromatic_cliques'] = witnesses
    if result['status'] == 'UNSAT_CHECKED':
        result['mathgraph_manifest'] = mathgraph_manifest(result, result['graph_sha256'], row, contract_hash, SOURCE)
    directory.mkdir(exist_ok=True)
    (directory / 'result.json').write_text(json.dumps(result, indent=2))
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--corpus', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--solver', required=True)
    p.add_argument('--checker', required=True)
    p.add_argument('--workers', type=int, default=4)
    a = p.parse_args()
    assert digest(a.corpus) == PIN
    lines = a.corpus.read_bytes().splitlines()
    assert len(lines) == 328
    a.out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    contract = root / 'docs/research/ramsey-continuations-20261205-protocol.md'
    contract_hash = digest(contract)
    ranked = sorted(range(2, len(lines)), key=lambda i: sha256(lines[i]).hexdigest())
    train, held = ranked[:16], ranked[16:]
    metadata = {'corpus_sha256': PIN, 'contract_sha256': contract_hash,
        'source': SOURCE, 'training_rows': train, 'heldout_rows': held,
        'excluded_exploratory_rows': [0, 1], 'solver_sha256': digest(Path(a.solver)),
        'checker_sha256': digest(Path(a.checker)),
        'source_files': {str(f.relative_to(root)): digest(f) for f in [Path(__file__), root/'mathgraph/ramsey_extensions.py', contract]},
        'catalogue_completeness': 'UNKNOWN', 'global_R55': 'UNKNOWN'}
    (a.out / 'protocol.json').write_text(json.dumps(metadata, indent=2))
    started = time.perf_counter()
    results = {}
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for r in pool.map(task, [(i, lines[i], str(a.out), a.solver, a.checker, contract_hash) for i in train]):
            results[r['row']] = r
            print('TRAIN', r['row'], r['status'], round(r.get('elapsed_s',0),3), flush=True)
    # Reduce each training proof to graph clauses, then independently solve and
    # check the reduced formula. The extracted support alone is never trusted.
    rules = []
    acquisition_s = 0
    for row in train:
        r = results[row]
        if r['status'] != 'UNSAT_CHECKED':
            continue
        support = tuple(tuple(c) for c in r['support'])
        reduced = solve_checked(support, 42, 2, a.out / f'support-{row:03d}', a.solver, a.checker)
        acquisition_s += reduced.get('elapsed_s',0)
        (a.out / f'support-{row:03d}' / 'result.json').write_text(json.dumps(reduced, indent=2))
        if reduced['status'] == 'UNSAT_CHECKED':
            rules.append(Obstruction(frozenset(support),2,str(row),reduced['proof_sha256'],True))
            flipped = frozenset(tuple(-v for v in c) for c in support)
            rules.append(Obstruction(flipped,2,str(row)+'-color-complement',reduced['proof_sha256'],True))
    (a.out / 'frozen-rules.json').write_text(json.dumps([
        {'source_id':r.source_id,'bound':r.bound,'proof_sha256':r.proof_sha256,'support':sorted(r.support)} for r in rules], indent=2))
    print('RULES_FROZEN',len(rules),flush=True)
    lookup_s = 0
    hits = {}
    # Look up every held-out target before opening any target solver result.
    for row in held:
        clauses = extension_clauses(decode_graph6(lines[row]))
        t = time.perf_counter()
        matching = next((r.source_id for r in rules if r.applies(clauses,2)), None)
        lookup_s += time.perf_counter()-t
        if matching is not None:
            hits[row] = matching
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        order = held + [0,1]
        for j,r in enumerate(pool.map(task, [(i, lines[i], str(a.out), a.solver, a.checker, contract_hash) for i in order])):
            results[r['row']] = r
            if r['row'] in hits:
                assert r['status']=='UNSAT_CHECKED'
            if j % 16 == 0 or r['status'] != 'UNSAT_CHECKED':
                print('EVAL',j+1,'/',len(order),'ROW',r['row'],r['status'],round(r.get('elapsed_s',0),3),flush=True)
    counts = {s:sum(r['status']==s for r in results.values()) for s in ['UNSAT_CHECKED','SAT_CHECKED','UNKNOWN']}
    baseline_s = sum(results[i].get('elapsed_s',0) for i in held)
    avoided_s = sum(results[i].get('elapsed_s',0) for i in hits)
    training_s = sum(results[i].get('elapsed_s',0) for i in train)
    summary = dict(metadata, counts=counts, rows=len(results), wall_s=time.perf_counter()-started,
        heldout_count=len(held), checked_training_rules=len(rules), heldout_support_hits=hits,
        exact_full_graph_cache_hits=0, lookup_s=lookup_s, training_solver_check_s=training_s,
        reduced_support_solver_check_s=acquisition_s, baseline_heldout_solver_check_s=baseline_s,
        avoided_heldout_solver_check_s=avoided_s,
        amortized_replay_cost_s=training_s+acquisition_s+lookup_s+baseline_s-avoided_s,
        baseline_replay_cost_s=baseline_s,
        equally_informed_ledger='Identical subset operation, identical decisions: no unique MathGraph advantage',
        comparison_kind='recorded cold calls plus measured lookup/acquisition, not a three-system live timing trial',
        sat_rows=[{'row':i,**{k:r[k] for k in ['red_neighbours','defect','new_monochromatic_cliques']}} for i,r in results.items() if r['status']=='SAT_CHECKED'],
        transfer_status='WARRANTED_BOUNDED' if hits else 'REJECTED_FOR_UNCHANGED_LABEL_SUPPORT_ROUTE',
        new_global_bound=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({k:summary[k] for k in ['counts','wall_s','heldout_count','heldout_support_hits','transfer_status']},indent=2),flush=True)


if __name__ == '__main__':
    main()
