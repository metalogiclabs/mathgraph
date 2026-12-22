import random,hashlib,json,itertools,sys
from pathlib import Path
import prompt_toolkit
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.document import Document

def check():
    root=Path(prompt_toolkit.__file__).parent
    for f,h in [('buffer.py','65fc7dea7ee112404a6431eb70c7446b614ae7153fc07894c8d6bf3dfff0fd22'),
                ('document.py','2d5757568ce8bad1da2be5e4e4cd87ec33798d6687753233c141c133f56791d7')]:
        assert hashlib.sha256((root/f).read_bytes()).hexdigest()==h

def native(word,l,r):
    b=Buffer(document=Document(l+r,len(l)))
    for a in word:
        if a=='0':b.insert_text('q',move_cursor=False)
        if a=='1':b.delete_before_cursor()
        if a=='2':b.insert_text('j')
        if a=='3':b.delete()
        if a=='4':b.insert_text('m',move_cursor=False)
        if a=='5':b.insert_text('v')
    return b.document.text_before_cursor,b.document.text_after_cursor

def probes():
    return [''.join(t) for k in range(3) for t in itertools.product('012345',repeat=k)]
if __name__=='__main__':
    if sys.argv[1]=='live':check()
    ids={}
    rows=[ids.setdefault(native(w,'####','$$$$'),len(ids)) for w in probes()]
    print('observations',len(rows),'classes',len(ids))
    Path('observations.json').write_text(json.dumps(rows))
