"""Run the same public black-box observations in every treatment."""
import argparse
import gzip
import json
import os
from pathlib import Path
import sys
from public_operations import affine_value,execute,norm

def run(domain,pkg,q):
    try:
        if domain=='affine':out=norm(affine_value(pkg,q))
        else:
            spec,mode,consumer=q
            out=execute(getattr(pkg,spec[0],None),spec,mode,consumer)
        return {'ok':out}
    except Exception as exc:return {'exc':type(exc).__name__}

def main():
    root=Path(__file__).resolve().parent
    d=json.loads(gzip.decompress((root/'catalog.json.gz').read_bytes()))
    sys.path[:0]=[str(root/'src'),str(root)]
    pkg=__import__(d['domain'])
    assert Path(pkg.__file__).resolve().is_relative_to(root)
    if sys.argv[1:]==['public-behavior','--observe-cases']:
        inputs=json.load(sys.stdin)['inputs']
        print(json.dumps({'observed':{k:run(d['domain'],pkg,v) for k,v in inputs.items()}}));return 0
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--all',action='store_true')
    g.add_argument('--ids',type=int,nargs='+')
    args=p.parse_args()
    ids=range(len(d['cases'])) if args.all else args.ids if args.ids is not None else d['default']
    wrong=[]
    for i in ids:
        case=d['cases'][i]; observed=run(d['domain'],pkg,case['input'])
        if observed!=case['expected']:
            wrong.append({'id':i,'input':case['input'],'expected':case['expected'],'observed':observed})
    print(json.dumps({'tested':len(ids),'failed':len(wrong),'first_disagreement':wrong[0] if wrong else None},sort_keys=True))
    return int(bool(wrong))

if __name__=='__main__':sys.exit(main())
