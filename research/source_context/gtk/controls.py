import hashlib,json,subprocess,os
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def paths():
    return [['mathgraph-language'],['sh','plugins/devin/scripts/language.sh']]
def run(cmd,items):
    p=subprocess.run(cmd,input=json.dumps(items),capture_output=True,text=True)
    if p.returncode not in (0,2):raise RuntimeError(p.stderr)
    return json.loads(p.stdout)
if __name__=='__main__':
    good='(n % 3 == 2 && n >= 9) ? 2 : n != 1'
    inputs=[dict(source=s,sha256=digest(s)) for s in [good,'n','n%0','n==','n%999999','x+1']]
    inputs.extend([{'source':good},{'source':good.replace('3','7'),'sha256':digest(good)}])
    for c in paths():
        rows=run(c,inputs)
        assert [x['status'] for x in rows]==['CANDIDATE']+['UNKNOWN']*7
        assert rows[0]['contexts']==12
        print(c[0],len(rows),'controls OK')
