"""Active finite model discovery. The only interface is symbols, ask and refute."""
def learn(symbols,ask,refute):
    cache={}
    def query(w):
        if w not in cache:
            cache[w]=ask(w)
        return cache[w]
    words=['']
    tests=['']
    errors=[]
    def row(w):return tuple(query(w+t) for t in tests)
    for _ in range(64):
        # Close the current experiments, discovering states as needed.
        reps={row(''):''}
        for w in words:
            reps.setdefault(row(w),w)
        todo=list(reps.values())
        for w in todo:
            for c in symbols:
                v=w+c
                k=row(v)
                if k not in reps:
                    if len(reps)>=128:raise ValueError('state budget')
                    reps[k]=v
                    todo.append(v)
        if len(todo)>128:raise ValueError('state budget')
        index={row(w):i for i,w in enumerate(todo)}
        model=[(int(query(w)),[index[row(w+c)] for c in symbols]) for w in todo]
        bad=refute(model)
        if bad is None:
            return model,todo,tests,errors,cache
        errors.append(bad)
        # Find the first transition where substituting its representative
        # changes the answer on the remaining suffix.
        state=0
        for i,c in enumerate(bad):
            nxt=model[state][1][symbols.index(c)]
            tail=bad[i+1:]
            if query(todo[state]+c+tail)!=query(todo[nxt]+tail):
                tests.append(tail)
                words=todo+[todo[state]+c]
                break
            state=nxt
        else:raise ValueError('oracle disagreement')
    raise ValueError('refinement budget')
