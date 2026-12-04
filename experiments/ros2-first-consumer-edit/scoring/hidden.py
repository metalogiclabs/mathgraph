"""Hidden acceptance cases for the consumer migration. Execute only in the scoring environment."""
import hashlib
import json
import random
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from mcap.writer import Writer, CompressionType

def cases():
    rng=random.Random(43210815)
    patterns=(
        dict(start_offset=1,duration=9),dict(duration=8),dict(start_offset=0,duration=8),
        dict(start_offset=4),dict(start_time=16,start_offset=3,duration=9),
        dict(topics=["t1"],reverse=True,start_offset=1,duration=12),
        dict(topics=["missing"],duration=3),dict(start_time=0,end_time=100000),
        dict(start_offset=3,duration=0),dict(start_offset=2,duration=7,log_time_order=False),
        dict(start_offset=1,duration=19,reverse=True),dict(start_time=0,start_offset=1))
    for i in range(24):
        options=patterns[i%len(patterns)].copy()
        starts=[rng.randint(10,15),rng.randint(1000,2500)]
        if i%3==0: starts.reverse()
        if i%2==1: starts.append(rng.randint(3000,3900))
        streams=[]
        for j,start in enumerate(starts):
            ticks=[0,1,3,5,6,9,12,16,19]
            if i%4==0: ticks[5]=ticks[4]
            stream=[("t"+str(v%2),start+t,bytes([v+1,j,i])) for v,t in enumerate(ticks)]
            streams.append(stream)
        yield options,streams

def bag(path,rows):
    with path.open('wb') as f:
        writer=Writer(f,compression=CompressionType.NONE);writer.start()
        topics={t:writer.register_channel(t,'raw',0) for t in sorted({r[0] for r in rows})}
        for t,ts,value in rows:writer.add_message(topics[t],ts,value,ts)
        writer.finish()

def reference(rows,cfg):
    origin=min(r[1] for r in rows)
    start=cfg.get("start_time")
    if cfg.get("start_offset") is not None:
        start=(origin if start is None else start)+cfg["start_offset"]
    end=cfg.get("end_time")
    if cfg.get("duration") is not None:
        start=origin if start is None else start
        end=start+cfg["duration"]
    selected=[row for row in rows if (start is None or row[1]>=start) and (end is None or row[1]<end) and (not cfg.get('topics') or row[0] in cfg['topics'])]
    return selected[::-1] if cfg.get("reverse",False) else selected

def score(root):
    sys.path.insert(0,str(root))
    from application import read_series
    from robo_orchard_lab.dataset.experimental.mcap.reader import MakeIterMsgArgs
    trials=[]
    with TemporaryDirectory() as tmp:
        for i,(cfg,streams) in enumerate(cases()):
            paths=[]
            for j,rows in enumerate(streams):
                p=Path(tmp)/f"{i}_{j}.mcap";bag(p,rows);paths.append(p)
            opts=MakeIterMsgArgs(**cfg);before=opts.model_dump()
            expected=[reference(rows,cfg) for rows in streams]
            try:
                reads=[[[ (r.channel.topic,r.message.log_time,r.message.data) for r in group] for group in read_series(paths,opts)] for _ in range(2)]
                rows_ok=all(x==expected for x in reads); unchanged=before==opts.model_dump()
                trials.append(dict(case=i+1,rows=rows_ok,unchanged=unchanged,passed=rows_ok and unchanged))
            except Exception as e:
                trials.append(dict(case=i+1,passed=False,error=type(e).__name__))
    compat=[]
    for cfg,start,end in [({"start_offset":1},101,None),({"duration":3},100,103),({"start_time":17,"start_offset":2,"duration":0},19,19),({"start_offset":0,"duration":0},100,100),({"end_time":250},None,250),({},None,None)]:
        try:
            x=MakeIterMsgArgs(**cfg);x.update_time_range(100);compat.append((x.start_time,x.end_time,x.start_offset,x.duration)==(start,end,None,None))
        except Exception:compat.append(False)
    return {"passed":sum(x["passed"] for x in trials),"cases":trials,"compatibility":compat}

if __name__=="__main__":
    print(json.dumps(score(Path(sys.argv[1]).resolve()),sort_keys=True))
