"""Join predictions to native decisions, then separately score landmark identity."""
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

from verifier import range_veto

# Simulated ranges from the detected feature to two fixed anchors in metres.
# Neither range is fed into the EKF. All features are static.
ANCHORS = [(-18.,-9.),(20.,-6.)]
ERR = .025


def score(folder, seed):
    rng = random.Random(seed+29033)
    world = [tuple(map(float,line.split(','))) for line in (folder/'world').read_text().splitlines()]
    pred = [json.loads(line) for line in (folder/'pred').read_text().splitlines()]
    truth = [tuple(map(int,line.split())) for line in (folder/'labels').read_text().splitlines()]
    assert len(pred)==len(truth)>0
    c = Counter()
    ledger = []
    def sample(tag):
        return [math.dist(world[tag-1],a)+rng.uniform(-ERR,ERR) for a in ANCHORS]

    for k,((out,opened,n,zero),(d,tag,origin,seen)) in enumerate(zip(pred,truth)):
        assert len(opened)==len(set(opened)) and len(opened)<=n
        c['rows']+=1
        c['candidates']+=n
        c['disclosed']+=len(opened)
        c['unknown']+=out is None
        c['wrong_prediction']+=out is not None and d!=out
        c['zero_changes']+=zero is not None and d!=zero
        c['zero_unknown']+=zero is None
        c['no_read_nonempty']+=n>0 and not opened and out is not None
        c['empty']+=n==0
        current = sample(tag)
        if d==-1:
            c['new']+=1
            c['duplicate']+=seen
            ledger.append(current)
        elif d==0:
            c['drop']+=1
        else:
            c['matched']+=1
            wrong = tag!=origin
            c['wrong_id']+=wrong
            flags = [range_veto(a,b,ERR) for a,b in zip(ledger[d-1],current)]
            c['veto_first']+=flags[0]
            c['veto_second']+=flags[1]
            c['veto_either']+=any(flags)
            c['false_veto']+=any(flags) and not wrong
            c['wrong_without_read']+=wrong and out==d and not opened
            if wrong and c['wrong_id']==1:
                print('First identity error',k,'forecast',out,'native',d,
                      'observed',tag,'original',origin,'veto',flags)
    assert c['new']+c['drop']+c['matched']==c['rows']
    return c


if __name__=='__main__':
    total=Counter()
    for arg in sys.argv[1:]:
        folder=Path(arg)
        row=score(folder,int(folder.name))
        print(folder.name, json.dumps(row,sort_keys=True))
        total.update(row)
    print('TOTAL', json.dumps(total,sort_keys=True))
    assert total['rows'] and not total['wrong_prediction'] and not total['false_veto']
