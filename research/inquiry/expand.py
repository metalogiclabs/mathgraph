"""Only retry if a conflicting pair survives all allowed experiments.
Minimize maximum word length first beyond the original four, then
worst-case sum within that language. No new configuration edits."""
from discover import discover
from domains import adapter
import json

def expand(d):
    read,goal=adapter(d)
    def allowed(w,p):
        # Mask direct requests for a target, including congruent points.
        if d['domain']=='math' and int('1'+p,2)%d['prime']==d['target']:return 0
        if d['domain']=='software' and p==d['target']:return 0
        return read(w,p)
    barriers=[]
    for depth in (4,5,6):
        P=discover(d['base'],5,allowed,goal,depth=depth)
        if P['twin'] is None:break
        barriers.append([depth,P['twin']])
    P.update(depth=depth,barriers=barriers)
    return P
if __name__=='__main__':
    for d in json.load(open('public.json')):
        print(json.dumps(expand(d),separators=(',',':')))
