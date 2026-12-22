# Native libraries only; do not import this into the learner.
import json,posixpath,unicodedata,subprocess
tasks={'path':['red','blue','..','.'],'text':['a','\u0301','á','b','é','e']}
def reference(name,w):
    xs=[tasks[name][int(c)] for c in w]
    if name=='path':return posixpath.normpath('/'.join(xs))
    return unicodedata.normalize('NFC',''.join(xs))

def labels(name,words):
    ids={}
    return [ids.setdefault(reference(name,w),len(ids)) for w in words]
def node(name,words):
    cmd="""const [kind,tokens,ws]=JSON.parse(require('fs').readFileSync(0,'utf8'));
    const p=require('node:path').posix;
    console.log(JSON.stringify(ws.map(w=>{
        let t=[...w].map(c=>tokens[+c]);
        return kind==='path'? p.normalize(t.join('/')) : t.join('').normalize('NFC');
    })));"""
    return json.loads(subprocess.check_output(['node','-e',cmd],input=json.dumps([name,tasks[name],words]),text=True))
