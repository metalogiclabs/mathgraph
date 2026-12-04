"""Fresh-family test of standard core-packing composition, excluding probe row 0."""
import argparse,json,sys,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mathgraph.ramsey_extensions import decode_graph6,extension_clauses,reference_clauses,solve_checked
from mathgraph.clause_packing import construct_packing,replay_packing


def task(args):
    row,raw,out,solver,checker=args
    directory=Path(out)/f'row-{row:02d}';rows=decode_graph6(raw)
    clauses=extension_clauses(rows,4,6);assert clauses==reference_clauses(rows,4,6)
    packed=construct_packing(clauses,35,directory/'packing',solver,checker,maximum=8,timeout=10)
    assert replay_packing(clauses,35,directory/'packing',checker)==packed['lower_bound']
    target=packed['lower_bound']-1
    direct=solve_checked(clauses,35,target,directory/'monolithic',solver,checker,timeout=20)
    assert direct['status'] in ['UNSAT_CHECKED','UNKNOWN']
    result={'row':row,'graph_sha256':sha256(raw).hexdigest(),'lower_bound':packed['lower_bound'],
            'packing_s':packed['elapsed_s'],'direct_s':direct.get('elapsed_s'),
            'direct_status':direct['status'],'child_count':len(packed['children']),
            'stop':packed['stop'],'packing_replayed':True,
            'note':'Standard core packing; no automatic invention or unique advantage claimed'}
    (directory/'result.json').write_text(json.dumps(result,indent=2));return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--corpus',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--solver',required=True);p.add_argument('--checker',required=True)
    a=p.parse_args();raw=a.corpus.read_bytes();assert sha256(raw).hexdigest()=='89a39d9cccb6a538e8d71d8e82abf84030ff9cde400727291b978fbad0003fc3'
    lines=raw.splitlines();assert len(lines)==37;a.out.mkdir(parents=True,exist_ok=True);start=time.perf_counter();results=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for r in pool.map(task,[(i,lines[i],str(a.out),a.solver,a.checker) for i in range(1,37)]):
            results.append(r);print(json.dumps(r),flush=True)
    summary={'source_sha256':sha256(raw).hexdigest(),'excluded_probe_rows':[0],'fresh_rows':36,
             'results':results,'wall_s':time.perf_counter()-start,'scope':'Finite one-vertex defects for known (4,6,35) cores',
             'discovery_status':'Standard operation applied across a fresh family; novelty and unique advantage UNKNOWN'}
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))


if __name__=='__main__':main()
