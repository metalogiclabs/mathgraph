"""Discover a minimum family of binary experiments on a finite domain."""
import hashlib
import json
import sys
from itertools import combinations

def digest(rows):
    return hashlib.sha256('\n'.join(rows).encode()).hexdigest()

def discover(data):
    rows = data.get('rows') if isinstance(data, dict) else None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 512:
        raise ValueError('rows')
    if not all(isinstance(r, str) and 1 <= len(r) <= 512 and
               len(r) == len(rows[0]) and not set(r)-set('01') for r in rows):
        raise ValueError('binary rectangle')
    if digest(rows) != data.get('sha256'):
        raise ValueError('digest')
    states = sorted(set(rows))
    pairs = list(combinations(states, 2))
    full = (1 << len(pairs))-1
    probes = {}
    for j in range(len(rows[0])):
        bits = int(''.join(str(int(a[j]!=b[j])) for a,b in pairs) or '0', 2)
        if bits:
            probes.setdefault(bits, j)
    fuel = 1000000
    def search(todo, k):
        nonlocal fuel
        fuel -= 1
        if fuel < 0:
            raise ValueError('search limit')
        if not todo:
            return []
        if not k:
            return None
        pivot = todo & -todo
        for mask,j in probes.items():
            if pivot & mask:
                tail = search(todo & ~mask, k-1)
                if tail is not None:
                    return [j]+tail
    for k in range((len(states)-1).bit_length(),len(states)):
        chosen = search(full,k)
        if chosen is not None:
            break
    chosen.sort()
    book = {''.join(r[j] for j in chosen): r for r in states}
    if len(book) != len(states):
        raise RuntimeError('collision')
    return dict(status='CANDIDATE',sha256=digest(rows),columns=chosen,decode=book)

def main():
    try:
        print(json.dumps(discover(json.load(sys.stdin)),sort_keys=True))
    except ValueError as exc:
        print(json.dumps(dict(status='UNKNOWN',reason=str(exc))))
        sys.exit(2)

if __name__ == '__main__':
    main()
