import json,sys
from vm import run
def predict(m,w):
    state=m['start'][:]
    for x in w:
        state=[run(t,v) for t,v in zip(m['actions'][int(x)],state,strict=True)]
        for v in state:run(m['grammar'],v)
    return [s[::m['direction']] for s in state]
if __name__=='__main__':
    model,words=json.load(sys.stdin)
    print(json.dumps([predict(model,w) for w in words]))
