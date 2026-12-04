"""Exact finite book-Ramsey encoding with sound Goodman degree filtering.

No UNSAT claim is promoted until the proof is checked and all degree cases
are covered. Every SAT witness is evaluated directly on its adjacency matrix.
"""
from __future__ import annotations
import argparse,json,itertools,subprocess,time,sys,resource
from pathlib import Path
from pysat.formula import IDPool
from pysat.card import CardEnc,EncType,ITotalizer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mathgraph.ramsey_extensions import write_dimacs


def goodman_cost(n,r,s,d):
    return 3*d*d-(3*(n-1)+r-s)*d+(n-1)*(n-s-1)


def check_book(rows,r,s):
    n=len(rows);full=(1<<n)-1;violations=[]
    for u in range(n):
        for v in range(u+1,n):
            red=bool(rows[u]>>v&1)
            count=(rows[u]&rows[v]).bit_count() if red else ((full^rows[u]^(1<<u))&(full^rows[v]^(1<<v))).bit_count()
            if count >= (r if red else s):violations.append((u,v,'red' if red else 'blue',count))
    return violations


def build(n,r,s,minimum_degree=None,degree_filter=True):
    pool=IDPool();cnf=[]
    edges={(u,v):pool.id(('e',u,v)) for u in range(n) for v in range(u+1,n)}
    red_tri={pair:[] for pair in edges};blue_tri={pair:[] for pair in edges}
    for vs in itertools.combinations(range(n),3):
        es=[edges[p] for p in itertools.combinations(vs,2)]
        red=pool.id(('red-triangle',*vs));blue=pool.id(('blue-triangle',*vs))
        cnf.extend([[-red,e] for e in es]);cnf.append([-e for e in es]+[red])
        cnf.extend([[-blue,-e] for e in es]);cnf.append(es+[blue])
        for pair in itertools.combinations(vs,2):red_tri[pair].append(red);blue_tri[pair].append(blue)
    for pair in edges:
        for literals,bound in [(red_tri[pair],r-1),(blue_tri[pair],s-1)]:
            if bound<len(literals):cnf.extend(CardEnc.atmost(literals,bound=bound,vpool=pool,encoding=EncType.seqcounter).clauses)
    degree_domains={}
    if degree_filter:
        from pysat.pb import PBEnc,EncType as PBType
        costs=[goodman_cost(n,r,s,d) for d in range(n)];minimum=min(costs)
        allowed=[d for d,c in enumerate(costs) if c+(n-1)*minimum<=0]
        if minimum_degree is not None:allowed=[d for d in allowed if d>=minimum_degree]
        budget=-n*minimum;weighted=[];weights=[]
        if not allowed:return [[]],edges,{'allowed':[]}
        for v in range(n):
            domain=[minimum_degree] if v==0 and minimum_degree is not None else allowed
            selectors=[pool.id(('degree',v,d)) for d in domain]
            cnf.extend(CardEnc.equals(selectors,bound=1,vpool=pool,encoding=EncType.seqcounter).clauses)
            pos=[edges[tuple(sorted((u,v)))] for u in range(n) if u!=v]
            with ITotalizer(lits=pos,ubound=n-1,top_id=pool.top) as total:
                cnf.extend(total.cnf.clauses);pool.top=total.top_id;upper=total.rhs[:]
            with ITotalizer(lits=[-e for e in pos],ubound=n-1,top_id=pool.top) as total:
                cnf.extend(total.cnf.clauses);pool.top=total.top_id;complement_upper=total.rhs[:]
            for d,selector in zip(domain,selectors):
                if d<n-1:cnf.append([-selector,-upper[d]])
                if n-1-d<n-1:cnf.append([-selector,-complement_upper[n-1-d]])
                weight=costs[d]-minimum
                if weight:weighted.append(selector);weights.append(weight)
            degree_domains[v]=domain
        if weighted:
            cnf.extend(PBEnc.atmost(lits=weighted,weights=weights,bound=budget,vpool=pool,encoding=PBType.bdd).clauses)
        if minimum_degree is not None:
            for v in range(1,n):cnf.append([edges[(0,v)] if v<=minimum_degree else -edges[(0,v)]])
            # For A=N(0), B=V\(A union {0}), book-freedom gives
            # sum_A degree - sum_B degree <= r*d_0-|B|*(|B|-s).
            # Derive this from 2*edges(A)<=d_0*(r-1) and
            # 2*edges(B)>=|B|*(|B|-s), cancelling cross edges.
            b=n-1-minimum_degree
            rhs=r*minimum_degree-b*(b-s)
            literals=[];weights=[]
            for v in range(1,n):
                for d in degree_domains[v]:
                    coefficient=d if v<=minimum_degree else -d
                    if coefficient>0:literals.append(pool.id(('degree',v,d)));weights.append(coefficient)
                    elif coefficient<0:
                        literals.append(-pool.id(('degree',v,d)));weights.append(-coefficient);rhs-=coefficient
            if rhs<0:cnf.append([])
            elif literals:cnf.extend(PBEnc.atmost(lits=literals,weights=weights,bound=rhs,vpool=pool,encoding=PBType.bdd).clauses)
    return cnf,edges,{'degree_domains':degree_domains,'goodman_costs': [goodman_cost(n,r,s,d) for d in range(n)]}


def main():
    from hashlib import sha256
    source_sha256=sha256(Path(__file__).read_bytes()).hexdigest()
    p=argparse.ArgumentParser();p.add_argument('--n',type=int,required=True);p.add_argument('--red',type=int,required=True);p.add_argument('--blue',type=int,required=True)
    p.add_argument('--minimum-degree',type=int);p.add_argument('--out',type=Path,required=True);p.add_argument('--solver',required=True);p.add_argument('--seconds',type=int,default=180)
    p.add_argument('--proof-mib',type=int,default=128)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);started=time.perf_counter()
    cnf,edges,metadata=build(a.n,a.red,a.blue,a.minimum_degree)
    write_dimacs(a.out/'instance.cnf',cnf)
    print('ENCODED',a.minimum_degree,'clauses',len(cnf),'seconds',time.perf_counter()-started,flush=True)
    del cnf
    def proof_limit():
        maximum=a.proof_mib*1024*1024
        resource.setrlimit(resource.RLIMIT_FSIZE,(maximum,maximum))
    with (a.out/'solver.log').open('wb') as log:
        proc=subprocess.run([a.solver,'-t',str(a.seconds),str(a.out/'instance.cnf'),str(a.out/'proof.drat')],stdout=log,stderr=subprocess.STDOUT,preexec_fn=proof_limit)
    status='UNKNOWN';rows=None
    if proc.returncode==10:
        output=(a.out/'solver.log').read_text();model={abs(int(x)):int(x)>0 for line in output.splitlines() if line.startswith('v ') for x in line[2:].split() if int(x)}
        rows=[0]*a.n
        for (u,v),var in edges.items():
            if model[var]:rows[u]|=1<<v;rows[v]|=1<<u
        assert not check_book(rows,a.red,a.blue)
        status='SAT_WITNESS_CHECKED'
    elif proc.returncode==20:status='UNSAT_REQUIRES_PROOF_CHECK'
    result=dict(n=a.n,red=a.red,blue=a.blue,minimum_degree=a.minimum_degree,status=status,solver_exit=proc.returncode,elapsed_s=time.perf_counter()-started,rows=rows,metadata=metadata,source_sha256=source_sha256)
    (a.out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k] for k in ['minimum_degree','status','elapsed_s']}),flush=True)


if __name__=='__main__':main()
