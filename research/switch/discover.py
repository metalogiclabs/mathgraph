"""Local DTD content semantics projected to unary child paths."""
def options(c):
    if c is None or c.type=='pcdata':
        return True,set()
    if c.type=='element':
        return c.occur in ('opt','mult'),{c.name}
    x,a=options(c.left)
    y,b=options(c.right)
    if c.type=='or':
        empty,one=x or y,a|b
    elif c.type=='seq':
        empty,one=x and y,(a if y else set())|(b if x else set())
    else:raise ValueError(c.type)
    return empty or c.occur in ('opt','mult'),one

def graph(dtd):
    elements=list(dtd.iterelements())
    names={e.name for e in elements}
    if len(names)!=len(elements) or not names:raise ValueError('ambiguous or empty')
    G={}
    for e in elements:
        ok,children=(True,names) if e.type=='any' else options(e.content)
        if not children<=names:raise ValueError('undeclared child')
        G[e.name]=[e.prefix,ok,sorted(children)]
    return G

def route(G,a,goal):
    todo=[[a]]
    seen={a}
    for path in todo:
        if goal(path[-1]):return path
        for b in G[path[-1]][2]:
            if b not in seen:
                seen.add(b)
                todo.append(path+[b])
    return None

def proposals(G):
    for a in sorted(G):
        core=route(G,a,lambda t:G[t][1])
        if not core:continue
        # Return paths produce composable words, including multi-element ones.
        paths=[]
        for b in G[a][2]:
            p=route(G,b,lambda t:t==a)
            if p:paths.append([a]+p[:-1])
        if paths:
            p=paths[0]
            yield core,[p]
            if len(paths)>1:
                q=paths[1]
                yield core,[p+q,q+p]
        else:
            parents=[t for t in sorted(G) if a in G[t][2] and t not in G[t][2]]
            yield core,[[parents[0] if parents else a]]

def classify(G,core,blocks):
    def chain(xs):
        return all(y in G[x][2] for x,y in zip(xs,xs[1:]))
    if not chain(core) or not G[core[-1]][1]:raise ValueError('core')
    if not 1<=len(blocks)<=2 or not all(blocks):raise ValueError('arity')
    if len(set(map(len,blocks)))!=1 or len(set(map(tuple,blocks)))!=len(blocks):
        raise ValueError('not a fixed width code')
    starts={chain(b+core) for b in blocks}
    repeats={chain(b+c) for b in blocks for c in blocks}
    if len(starts)!=1 or len(repeats)!=1:raise ValueError('mixed transitions')
    start,loop=starts.pop(),repeats.pop()
    if len(blocks)==2 and not (start and loop):raise ValueError('mixed support')
    # Equal-depth words are separated by their exact reversed block continuations.
    family='finite' if not (start and loop) else 'counter' if len(blocks)==1 else 'stack'
    return dict(core=core,blocks=blocks,start=start,loop=loop,family=family)

def predict(r,u,v):
    k=r['family']
    if k=='finite':
        state=0 if not u else 1 if len(u)==1 and r['start'] else 2
        return state!=2 and len(v)==state
    if k=='counter':return len(u)==len(v)
    if k=='stack':
        memory=list(u)
        for b in v:
            if not memory or b!=memory.pop():return False
        return not memory
    raise ValueError(k)
