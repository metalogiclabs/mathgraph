"""Discovery is offline. Only formal constraints below, no implementation calls."""
import json
from itertools import product
from pathlib import Path
from mathgraph_check.inquiry import discover


def rotations():
    # Engineering convention, projective normalization. Construct by action
    # on basis vectors, not by importing either implementation.
    groups={}
    for q in product((-1,0,1),repeat=4):
        w,*v=q
        n=sum(a*a for a in q)
        if n==0: continue
        m=[]
        for i,j in product(range(3),repeat=2):
            cross=(v[(i+1)%3]*int(j==(i+2)%3)-v[(i+2)%3]*int(j==(i+1)%3))
            m.append((2*w*w-n)*int(i==j)+2*v[i]*v[j]-2*w*cross)
        if all(a%n==0 for a in m):
            groups.setdefault(tuple(a//n for a in m),[]).append(q)
    inputs=sorted(groups)
    choices=[[q for q in groups[m] if q[0]>=0] for m in inputs]
    menu=list(product(range(len(inputs)),range(4)))
    worlds=list(product(*choices))
    answers=[[((row[i][j] if j==0 else -row[i][j])>0) for i,j in menu] for row in worlds]
    # A looser source with only "represents" has independent choices per input.
    loose=1
    for g in groups.values(): loose*=len(g)
    return dict(inputs=inputs,options=choices,menu=menu,worlds=worlds,answers=answers,
                weaker_worlds=loose)


def rings():
    # Enumerate relations without seeding a preferred comparison policy.
    inputs=list(range(1,5))
    menu=list(product(range(4),repeat=2))
    worlds=[]
    for bits in product([False,True],repeat=len(menu)):
        eq=dict(zip(menu,bits))
        if not all(eq[i,i] for i in range(4)): continue
        if any(eq[i,j]!=eq[j,i] for i,j in menu): continue
        if any(eq[i,j] and eq[j,k] and not eq[i,k] for i,j,k in product(range(4),repeat=3)): continue
        worlds.append(bits)
    return dict(inputs=inputs,menu=menu,worlds=worlds,answers=worlds)


def run(name,data):
    rows=data['answers']
    fine=discover(rows,list(map(tuple,data['worlds'])))
    # Physical action or an unfolding reader sees no variation in this fragment.
    coarse=discover(rows,[0]*len(rows))
    assert coarse['status']=='settled'
    data.update(fine=fine,coarse=coarse)
    questions=[]
    for item in fine['basis']:
        i,j=data['menu'][item['columns'][0]]
        a,b=item['pair']
        if name=='pkc':
            q=f"For matrix {data['inputs'][i]}, must SPICE component {j} be positive?"
        else:
            key=lambda n,t:'&'+t+' '+'['*n+'*'+t+']'*n
            q=f"Duplicate keys? ? {key(i+1,'a')} / : 0 / ? {key(j+1,'b')} / : 1"
        questions.append(dict(question=q,alternatives=[data['worlds'][a][i],data['worlds'][b][i]]
                              if name=='pkc' else [a,b], **item))
    data['questions']=questions
    print('RESULT',name,len(rows),'worlds',len(questions),'questions',questions[fine['next']])
    for answer in [False,True]:
        j=questions[fine['next']]['columns'][0]
        live=[r for r in rows if r[j]==answer]
        left=discover(live,list(map(tuple,live)))
        print('RESULT conditional',name,answer,len(live),len(left['basis']))
    Path(name+'.json').write_text(json.dumps(data,sort_keys=True))
    return questions

Path('questions.json').write_text(json.dumps({n:run(n,d()) for n,d in
    [('pkc',rotations),('yaml',rings)]},indent=2))
