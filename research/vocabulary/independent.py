"""Re-execute observations column-first, without importing discovery."""
import json,sys,subprocess
from pathlib import Path
from itertools import combinations
for name,cmd,stem in [('cpp',['./native'],'1'),('perl',['perl','native.pl'],'1'),
                      ('toml',[sys.executable,'native.py'],'1'),('js',['node','native.js'],'1.2.3')]:
    record=json.loads(Path(name+'.json').read_text())
    chars=list(map(chr,range(32,127)))
    raw=subprocess.check_output(cmd,input=''.join(stem+x+y+'\n' for y in chars for x in chars),text=True)
    assert len(raw)==9025 and set(raw)<=set('01')
    rows=[raw[i::95] for i in range(95)]
    assert rows==record['rows']
    cols=record['result']['columns']
    def valid(c):
        classes={}
        for row in rows:
            key=tuple(row[j] for j in c)
            if classes.setdefault(key,row)!=row:
                return False
        return True
    assert valid(cols)
    assert not any(valid(c) for k in range(len(cols)) for c in combinations(range(95),k))
    for row in rows:
        assert record['result']['decode'][''.join(row[j] for j in cols)]==row
    print(name,'9025 native matches, minimum',len(cols))
