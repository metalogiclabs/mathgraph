"""Compile a two-output recurrence into a program that emits closed successors."""
from pathlib import Path
import json
from vm import run
def get(i):return ['get',i]
def arg(i):return ['arg',i]
def bind(f,**kwargs):return ['bind',f,kwargs]
def build(rules):
    # Entries 0/1 are query and feedback. Entries 2/3 are the compiled functions.
    # Entries 4/5 compute new function bodies. Entries 6/7 are their source templates.
    query=bind(get(2),z=arg(0))
    bodies=[bind(get(i),x=arg(0),y=arg(1)) for i in (4,5)]
    u,v=bodies
    sub=dict(a=u,b=v,c=bind(u,z=['quote','x']),d=bind(v,z=['quote','x']),e=['quote','y'])
    child=['list',get(0),get(1),u,v,bind(get(6),**sub),bind(get(7),**sub),get(6),get(7)]
    teach=['require',bind(get(3),z=arg(0)),child]
    # Bootstrap through the same compiler expressions.
    p=[query,teach,['q','0'],['q','1'],['q','0'],['q','1'],*rules]
    return run(child,p,[['q','0'],['q','0']])
if __name__=='__main__':
    Path('seed.json').write_text(json.dumps(build(json.load(open('rules.json'))),sort_keys=True))
