"""Only an integer-to-bool callable crosses the learner boundary."""
from datetime import datetime,timedelta
from dateutil.rrule import DAILY,rrule
import dateutil,secrets,hashlib,json
from discover import learn,predict
from pathlib import Path

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def run():
    print('dateutil',dateutil.__version__)
    origin=datetime(2026,1,1)
    modes=[(lag,period) for period in range(1,17) for lag in range(17-period)]
    secrets.SystemRandom().shuffle(modes)
    trials=[]
    for lag,period in modes:
        salt=secrets.token_hex()
        commitment=digest([salt,lag,period])
        print('commit',commitment,flush=True)
        rule=rrule(DAILY,dtstart=origin+timedelta(days=lag),interval=period)
        def ask(i):
            d=origin+timedelta(days=i)
            return rule.after(d,inc=True)==d
        result,obs=learn(ask)
        assert result['status']=='CONDITIONAL'
        pool=[i for i in range(4096) if i not in obs]
        predicted=[predict(result,i) for i in pool]
        key=digest(predicted)
        print('prediction',key,len(obs),flush=True)
        native={int((d-origin).days) for d in rule.between(origin,origin+timedelta(days=4095),inc=True)}
        assert predicted==[i in native for i in pool]
        print('reveal',lag,period,salt,len(pool),flush=True)
        trials.append(dict(lag=lag,period=period,salt=salt,commit=commitment,prediction=key,observations=obs,result=result))
    Path('trials.json').write_text(json.dumps(trials))
if __name__=='__main__':run()
