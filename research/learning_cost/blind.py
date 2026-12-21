import itertools,json,secrets,hashlib,subprocess
from learner import learn,design,quotient,predict
from pathlib import Path
def digest(x):return hashlib.sha256(json.dumps(x).encode()).hexdigest()
def execute():
    pool=[''.join(w) for n in range(1,11) for w in itertools.product('abc',repeat=n) if ''.join(w) not in design_set]
    keys=['aaa','aab','aba','abb','abc']
    secrets.SystemRandom().shuffle(keys)
    for idx,key in enumerate(keys):
        salt=secrets.token_hex()
        print('commit',digest([key,salt]),flush=True)
        proc=subprocess.Popen(['./oracle',key],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        transcript={}
        def ask(x):
            proc.stdin.write(x+'\n')
            proc.stdin.flush()
            y=proc.stdout.readline().strip()
            assert len(y)==len(x) and set(y)<=set('01')
            transcript[x]=y
            return [c=='1' for c in y]
        t=learn(ask)
        graph=quotient(t)
        assert list(transcript)==design()
        def simulate(x):
            q=0
            result=''
            for c in x:
                b,q=graph[q][ord(c)-97]
                result+='1' if b else '0'
            return result
        pred=list(map(simulate,pool))
        print('prediction',digest(pred),len(graph),flush=True)
        raw,_=proc.communicate('\n'.join(pool)+'\n')
        truth=raw.splitlines()
        assert proc.returncode==0 and truth==pred
        print('reveal',key,salt,len(truth),flush=True)
        Path('trial'+str(idx)+'.json').write_text(json.dumps(dict(key=key,salt=salt,training=transcript,model=graph,table=t)))
if __name__=='__main__':
    design_set=set(design())
    execute()
