"""Build the source-observable partition on top of the pinned count extractor."""
import json
import sys
from .source import analyze, derive


def atoms(t):
    if t[0] == 'lit':
        return
    if t[0] in ('lt','equal','mod'):
        yield tuple(t)
    else:
        for child in t[1:]:
            yield from atoms(child)


def infer(item):
    r = analyze(item)
    if r['status'] != 'CANDIDATE':
        return r
    terms = sorted(set(atoms(r['tree'])))
    features = [derive(t)[2] for t in terms]
    if len(terms)*r['contexts'] > 250000:
        return dict(status='UNKNOWN',reason='partition resource limit')
    classes = {}
    for n,output in enumerate(r['outputs']):
        vector = tuple(f(n) for f in features)
        prior = classes.setdefault(vector, (n,output))
        if prior[1] != output:
            return dict(status='UNKNOWN',reason='inconsistent observable class')
    r.update(observables=terms,representatives=[v[0] for v in classes.values()],
             observable_contexts=len(classes))
    return r


def main():
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:
            raise ValueError("input too large")
        items = json.loads(raw)
        if not isinstance(items,list) or not 1<=len(items)<=64:
            raise ValueError("expected 1..64 records")
        results = [infer(i) for i in items]
        print(json.dumps(results))
        return 0 if all(r['status']=='CANDIDATE' for r in results) else 2
    except (ValueError,RecursionError) as ex:
        print(json.dumps(dict(status="UNKNOWN",reason=str(ex))))
        return 2


if __name__ == '__main__':
    sys.exit(main())
