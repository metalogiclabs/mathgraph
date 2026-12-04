"""Checked composition of clause-disjoint finite obstructions.

If k pairwise disjoint subsets of a clause set are each unsatisfiable, every
assignment violates at least k clauses. This standard core-packing rule is a
reusable operation, not a claim that MathGraph invented a new MaxSAT technique.
"""
from __future__ import annotations
from pathlib import Path
import json,time
from mathgraph.ramsey_extensions import solve_checked


def canonical(clause):
    return tuple(sorted(set(clause)))


def validate_supports(whole, supports):
    """Verify only composition; child UNSAT proofs need a separate checker."""
    parent=[canonical(c) for c in whole]
    if len(set(parent)) != len(parent):
        raise ValueError('This checker requires distinct parent clauses')
    parent=set(parent);seen=set()
    for support in supports:
        normal={canonical(c) for c in support}
        if not normal or not normal.issubset(parent):
            raise ValueError('Missing or out-of-scope support')
        if normal & seen:
            raise ValueError('Overlapping support cannot be counted twice')
        seen.update(normal)
    return len(supports)


def construct_packing(whole,n,directory,solver,checker,maximum=8,timeout=10):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    remaining=tuple(whole);supports=[];children=[];started=time.perf_counter()
    stop='budget'
    for step in range(maximum):
        discovery=solve_checked(remaining,n,0,directory/f'discover-{step}',solver,checker,timeout)
        if discovery['status']!='UNSAT_CHECKED':
            stop=discovery['status'];break
        support=tuple(tuple(c) for c in discovery['support'])
        # Reprove the reduced support so the composed claim does not rely on
        # trusting either a core-extraction convention or unused parent clauses.
        qualified=solve_checked(support,n,0,directory/f'qualified-{step}',solver,checker,timeout)
        if qualified['status']!='UNSAT_CHECKED':
            stop='qualification_'+qualified['status'];break
        supports.append(support)
        child={'support':support,'cnf_sha256':qualified['cnf_sha256'],'proof_sha256':qualified['proof_sha256'],
               'cnf':str(Path(f'qualified-{step}')/'instance.cnf'),'proof':str(Path(f'qualified-{step}')/'proof.drat')}
        children.append(child)
        normalized={canonical(c) for c in support}
        remaining=tuple(c for c in remaining if canonical(c) not in normalized)
    bound=validate_supports(whole,supports)
    result={'status':'WARRANTED_FINITE' if bound else 'UNKNOWN','lower_bound':bound,
            'children':children,'stop':stop,'elapsed_s':time.perf_counter()-started,
            'global_ramsey_bound_changed':False,
            'rule':'Each clause-disjoint UNSAT subset forces one distinct violated clause'}
    (directory/'packing.json').write_text(json.dumps(result,indent=2))
    return result


def replay_packing(whole,n,directory,checker):
    """Recheck actual proof bytes and semantic support, ignoring status strings."""
    import subprocess
    from hashlib import sha256
    from mathgraph.ramsey_extensions import write_dimacs
    directory=Path(directory);result=json.loads((directory/'packing.json').read_text())
    supports=[]
    for child in result['children']:
        cnf=directory/child['cnf'];proof=directory/child['proof']
        if sha256(cnf.read_bytes()).hexdigest()!=child['cnf_sha256'] or sha256(proof.read_bytes()).hexdigest()!=child['proof_sha256']:
            raise ValueError('Changed child evidence')
        expected=directory/'replay-expected.cnf'
        write_dimacs(expected,[list(c) for c in child['support']])
        if expected.read_bytes()!=cnf.read_bytes():raise ValueError('Support/CNF mismatch')
        p=subprocess.run([checker,str(cnf),str(proof)],capture_output=True,timeout=20)
        if p.returncode!=0 or b's VERIFIED' not in p.stdout:raise ValueError('Rejected child proof')
        supports.append(child['support'])
    bound=validate_supports(whole,supports)
    if bound!=result['lower_bound']:raise ValueError('Claimed composition count differs')
    return bound
