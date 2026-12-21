import re
from re import _parser as parser
from collections import defaultdict
ABC=''.join(map(chr,range(1,128)))
def compile_ref(regex):
    if regex.flags & ~(re.UNICODE|re.VERBOSE|re.ASCII):raise ValueError('flags')
    ops=list(parser.parse(regex.pattern,regex.flags))
    if ops and ops[0][0]==parser.AT and ops[0][1]==parser.AT_BEGINNING:ops.pop(0)
    if ops and ops[-1][0]==parser.AT and ops[-1][1]==parser.AT_END:ops.pop()
    eps=defaultdict(set)
    arcs=[]
    def new():
        if len(arcs)>=2048:raise ValueError('size')
        arcs.append([])
        return len(arcs)-1
    def chars(k,v):
        if k==parser.LITERAL:return {chr(v)}
        if k==parser.RANGE:return {c for c in ABC if v[0]<=ord(c)<=v[1]}
        if k==parser.ANY:return set(ABC)-{'\n'}
        if k==parser.NOT_LITERAL:return set(ABC)-{chr(v)}
        if k==parser.IN:
            neg=v[0][0]==parser.NEGATE
            z=set().union(*(chars(*t) for t in v[int(neg):]))
            return set(ABC)-z if neg else z
        if k==parser.CATEGORY:
            f={parser.CATEGORY_DIGIT:str.isdecimal,parser.CATEGORY_SPACE:str.isspace,
               parser.CATEGORY_WORD:lambda c:c.isalnum() or c=='_'}[v]
            return {c for c in ABC if f(c)}
        raise ValueError(str(k))
    def emit(seq,a):
        for k,v in seq:
            b=new()
            if k==parser.SUBPATTERN:
                if v[1] or v[2]:raise ValueError('inline flags')
                eps[emit(v[-1],a)].add(b)
            elif k==parser.BRANCH:
                for branch in v[1]:eps[emit(branch,a)].add(b)
            elif k in (parser.MAX_REPEAT,parser.MIN_REPEAT):
                lo,hi,body=v
                for _ in range(lo):a=emit(body,a)
                eps[a].add(b)
                if hi==parser.MAXREPEAT:
                    t=new()
                    eps[a].add(t)
                    eps[emit(body,t)].update([t,b])
                else:
                    for _ in range(hi-lo):
                        a=emit(body,a)
                        eps[a].add(b)
            else:arcs[a].append((chars(k,v),b))
            a=b
        return a
    end=emit(ops,new())
    def closure(S):
        q=list(S)
        for a in q:
            for t in eps[a]-S:
                S.add(t)
                q.append(t)
        return frozenset(S)
    groups={}
    for c in ABC:
        sig=tuple(c in z for row in arcs for z,_ in row)
        groups.setdefault(sig,'')
        groups[sig]+=c
    symbols=''.join(g[0] for g in groups.values())
    todo=[closure({0})]
    ids={todo[0]:0}
    rows=[]
    for S in todo:
        out=[]
        for c in symbols:
            nxt=closure({b for i in S for z,b in arcs[i] if c in z})
            if nxt not in ids:
                if len(ids)>=256:raise ValueError('reference budget')
                ids[nxt]=len(ids)
                todo.append(nxt)
            out.append(ids[nxt])
        rows.append((int(end in S),out))
    return rows,symbols,list(groups.values())

def compare(A,B,symbols):
    todo=[(0,0)]
    access={(0,0):''}
    for a,b in todo:
        w=access[a,b]
        if A[a][0]!=B[b][0]:return w,None
        for i,c in enumerate(symbols):
            pair=A[a][1][i],B[b][1][i]
            if pair not in access:
                access[pair]=w+c
                todo.append(pair)
    return None,todo
