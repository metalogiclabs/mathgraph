"""Online state is per normalized graph within one native environment."""
from pathlib import Path
from statistics import median
from mgc7 import Compiler,normalize

class Online:
    def __init__(self,cc,kind,limit):
        self.kind=kind
        self.limit=limit
        self.entries={}
        root=Path('obj',kind)
        root.mkdir(exist_ok=True)
        self.builders=[Compiler(cc,k,root) for k in ['generic','whole','v7']]

    def request(self,raw,pilot):
        # No graph identifier, future request count, test inputs or timing feedback.
        key=tuple(map(normalize,raw))
        entry=self.entries.get(key)
        if entry is None:
            entry=[0,None,None]
            self.entries[key]=entry
        entry[0]+=1
        if self.kind!='v8':
            if entry[1] is None:
                index={'generic':0,'whole':1,'rows':2}[self.kind]
                entry[1]=self.builders[index].request(raw,3)[0]
            return entry[1],None
        if entry[2] is not None:
            return entry[1],['remember',entry[2]]
        if entry[1] is None:entry[1]=self.builders[0].request(raw,3)[0]
        if entry[0]<=self.limit or self.limit==128:
            return entry[1],['compute',0]
        plans=[entry[1]]+[b.request(raw,3)[0] for b in self.builders[1:]]
        samples=[[],[],[]]
        for t in range(6):
            for k in range(3):
                j=(t+k)%3
                ns=pilot(plans[j])
                if t:samples[j].append(ns)
        win=min(range(3),key=lambda j:median(samples[j]))
        entry[1]=plans[win]
        entry[2]=win
        return plans[win],['discover',win,samples]
