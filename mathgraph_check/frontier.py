"""Derive finite access experiments by saturating a glob position automaton."""
import hashlib
import json
import sys

DOMAIN = ''.join(map(chr, range(1,128)))

def compile_glob(p):
    stars = 0
    masks = dict.fromkeys(DOMAIN,0)
    n = i = 0
    while i < len(p):
        c = p[i]
        i += 1
        if c == '*':
            if n and stars & (1 << (n-1)):
                continue
            stars |= 1 << n
            chars = ''
        elif c == '?':
            chars = DOMAIN
        elif c == '[':
            j = p.index(']',i)
            group = p[i:j]
            i = j+1
            if not group or any(ch in group for ch in '[!^:'):
                raise ValueError('unsupported class')
            chars = ''
            while group:
                if len(group)>=3 and group[1]=='-' and group[0]<=group[2] and '-' not in group[0:3:2]:
                    chars += ''.join(map(chr,range(ord(group[0]),ord(group[2])+1)))
                    group = group[3:]
                elif group[0]=='-':
                    raise ValueError('unsupported range')
                else:
                    chars += group[0]
                    group = group[1:]
        else:
            chars = c
        for a in set(chars):
            masks[a] |= 1 << n
        n += 1
    return stars, masks, 1<<n

def discover(record):
    p = record.get('pattern') if isinstance(record,dict) else None
    if not isinstance(p,str) or len(p)>128 or any(c not in DOMAIN or c=='\\' for c in p):
        raise ValueError('pattern')
    if hashlib.sha256(p.encode()).hexdigest()!=record.get('sha256'):
        raise ValueError('pin')
    stars,masks,end = compile_glob(p)
    def close(q):
        return q | ((q & stars)<<1)
    def step(q,a):
        return close((q & stars) | ((q & masks[a])<<1))
    symbols = {}
    for a in sorted(DOMAIN,key=lambda c:(not c.isprintable(),c)):
        symbols.setdefault(masks[a],a)
    todo = [close(1)]
    paths = {todo[0]:''}
    for q in todo:
        for a in symbols.values():
            nxt = step(q,a)
            if nxt not in paths:
                if len(todo)>=1024 or len(paths[q])>=256:
                    raise ValueError('open frontier')
                todo.append(nxt)
                paths[nxt] = paths[q]+a
    return dict(status='CANDIDATE',sha256=record['sha256'],stars=stars,end=end,
                alphabet=list(symbols),masks=list(masks.values()),access=list(paths.values()),
                states=todo,answers=[bool(q & end) for q in todo])

def main():
    data = json.load(sys.stdin)
    out = []
    for record in data:
        try:
            out.append(discover(record))
        except ValueError as e:
            out.append(dict(status='UNKNOWN',reason=str(e)))
    print(json.dumps(out,sort_keys=True))

if __name__=='__main__':
    main()
