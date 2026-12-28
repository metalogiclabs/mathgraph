import yaml
from yaml.events import SequenceStartEvent, SequenceEndEvent, AliasEvent, ScalarEvent
from collections import Counter
def resolve(s,at_end):
    edges=[]; env={}; stack=[]
    for event in yaml.parse(s,Loader=yaml.CLoader):
        if isinstance(event,SequenceEndEvent):
            idx,name=stack.pop()
            if at_end and name: env[name]=idx
            continue
        if isinstance(event,AliasEvent): v=env[event.anchor]
        elif isinstance(event,ScalarEvent): v=None
        elif isinstance(event,SequenceStartEvent):
            v=len(edges); edges.append([])
            if not at_end and event.anchor: env[event.anchor]=v
        else: continue
        if stack: edges[stack[-1][0]].append(v)
        if isinstance(event,SequenceStartEvent): stack.append((v,event.anchor))
    def show(v,seen):
        if v is None:return 's'
        if v in seen:return 'cycle'
        return '['+','.join(show(x,seen|{v}) for x in edges[v])+']'
    return show(0,set())
