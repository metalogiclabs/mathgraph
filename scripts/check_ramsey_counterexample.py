"""Independent cardinality encoding and solver for the row-1 counterexample."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import json
from pysat.solvers import Solver
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mathgraph.ramsey_extensions import decode_graph6,reference_clauses,write_dimacs


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--corpus',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--checker',required=True)
    args=parser.parse_args()
    assert sha256(args.corpus.read_bytes()).hexdigest()=='067902e853d87b49bcef0d1d4c0e3bbadd238ee18bc65341b079a3ca4780eccb'
    raw=args.corpus.read_bytes().splitlines()[1]
    rows=decode_graph6(raw);clauses=reference_clauses(rows)
    selectors=list(range(43,43+len(clauses)));top=selectors[-1]
    cnf=[list(c)+[r] for c,r in zip(clauses,selectors)]
    previous_one=previous_two=None
    for selector in selectors:
        top+=1;one=top;top+=1;two=top
        cnf.append([-selector,one])
        if previous_one is None:
            cnf.append([-two])
        else:
            cnf.extend([[-previous_one,one],[-previous_two,two],
                        [-selector,-previous_one,two],[-selector,-previous_two]])
        previous_one,previous_two=one,two
    args.out.mkdir(parents=True,exist_ok=True)
    write_dimacs(args.out/'row1.cnf',cnf)
    with Solver(name='glucose4',bootstrap_with=cnf,with_proof=True) as solver:
        assert solver.solve() is False
        (args.out/'row1.drat').write_text('\n'.join(solver.get_proof())+'\n')
    p=subprocess.run([args.checker,str(args.out/'row1.cnf'),str(args.out/'row1.drat')],capture_output=True,timeout=20)
    (args.out/'checker.log').write_bytes(p.stdout+p.stderr)
    assert p.returncode==0 and b's VERIFIED' in p.stdout
    (args.out/'invalid.drat').write_text('0\n')
    invalid=subprocess.run([args.checker,str(args.out/'row1.cnf'),str(args.out/'invalid.drat')],capture_output=True,timeout=20)
    (args.out/'invalid-proof-checker.log').write_bytes(invalid.stdout+invalid.stderr)
    assert invalid.returncode!=0 and b's VERIFIED' not in invalid.stdout
    result={'source_row_zero_based':1,'source_row_one_based':2,
            'graph6':raw.decode(),'minimum_extension_defect_lower_bound':3,
            'status':'WARRANTED_FINITE','solver':'Glucose4 via PySAT',
            'encoding':'independent explicit two-event prefix automaton; reference combinations encoder',
            'proof_checker':'drat-trim','corrupt_proof_rejected':True,
            'cnf_sha256':sha256((args.out/'row1.cnf').read_bytes()).hexdigest(),
            'proof_sha256':sha256((args.out/'row1.drat').read_bytes()).hexdigest(),
            'global_R55':'UNKNOWN'}
    (args.out/'result.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
