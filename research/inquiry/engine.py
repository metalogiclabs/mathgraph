"""Finite minimax inquiry. Input nodes are [common acceptable actions,
list of [positive cost, nonempty possible successor list]]. Root is 0.
Null cost is impossible. A null query at finite cost means stop."""
import json,sys,heapq

def solve(graph):
    n=len(graph)
    if not n: raise ValueError("empty")
    incoming=[[] for _ in graph]
    pending={}
    heap=[]
    for i,(actions,queries) in enumerate(graph):
        if actions: heapq.heappush(heap,(0,i,-1))
        for j,(cost,children) in enumerate(queries):
            if type(cost)!=int or cost<=0 or not children: raise ValueError("query")
            pending[i,j]=len(children)
            for k in children:
                if type(k)!=int or not 0<=k<n: raise ValueError("successor")
                incoming[k].append((i,j,cost))
    answer=[None]*n
    while heap:
        value,i,q=heapq.heappop(heap)
        if answer[i] is not None: continue
        answer[i]=[value,None if q<0 else q,graph[i][0][0] if q<0 else None]
        # Last finalized outcome has greatest cost. Unresolved cycles never fire.
        for parent,j,c in incoming[i]:
            pending[parent,j]-=1
            if pending[parent,j]==0:
                heapq.heappush(heap,(value+c,parent,j))
    return answer

if __name__=="__main__":
    for line in sys.stdin:
        print(json.dumps(solve(json.loads(line)),separators=(',',':')))
