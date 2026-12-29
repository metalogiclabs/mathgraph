"""No model, reset depth, target word or state count supplied to the planner."""
from collections import deque
from inquiry import induce

def invent(tokens, observe):
    # Synthesize access words by extending only prefixes separated from reset.
    todo=deque([()])
    probes=0
    while todo and probes<4096:
        p=todo.popleft()
        for a in tokens:
            w=p+(a,)
            y,changed=observe(w)
            probes+=1
            if y:
                return w,probes
            if changed:
                todo.append(w)
    return None,probes

def recover(tokens, terminal, witness):
    # Challenge MathGraph only with the experiment, never a checker discrepancy.
    def challenge(model):
        code,cols,out,_=model
        s=0
        for a in witness:
            s=cols[code[a]][s]
        if not out[s]:
            return witness
    return induce(tokens,terminal,challenge)[0]
