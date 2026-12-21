from learner import learn,design,quotient
from sympy.utilities.iterables import uniq
import sympy,itertools,secrets,hashlib,json
from pathlib import Path

def digest(data):
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()

def native(x,mapping):
    emitted=[False]*len(x)
    def inputs():
        for i,c in enumerate(x):
            nonlocal_index[0]=i
            yield mapping[c]
    nonlocal_index=[-1]
    out=[]
    for item in uniq(inputs()):
        emitted[nonlocal_index[0]]=True
        out.append(item)
    return emitted,out

def run():
    print(sympy.__version__)
    keys=['aaa','abb','abc','aab','aba']
    secrets.SystemRandom().shuffle(keys)
    train=set(design())
    pool=[''.join(p) for n in range(1,11) for p in itertools.product('abc',repeat=n) if ''.join(p) not in train]
    for key in keys:
        salt=secrets.token_hex()
        print('commit',digest([key,salt]),flush=True)
        mapping=dict(zip('abc',map(sympy.Symbol,key)))
        calls=[]
        def ask(x):
            calls.append(x)
            return native(x,mapping)[0]
        model=quotient(learn(ask))
        assert calls==design()
        def execute(x):
            q=0
            y=''
            for c in x:
                v,q=model[q]['abc'.index(c)]
                y+=str(int(v))
            return y
        pred=list(map(execute,pool))
        print('prediction',digest(pred),len(model),flush=True)
        for x,y in zip(pool,pred):
            emitted,out=native(x,mapping)
            assert emitted==[c=='1' for c in y]
            assert [mapping[c] for c,b in zip(x,y) if b=='1']==out
        print('reveal',key,salt,len(pool),flush=True)
if __name__=='__main__':run()
