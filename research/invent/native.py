import importlib.util,hashlib
from pathlib import Path
from functools import lru_cache

def sources():
    for line in Path('pins').read_text().splitlines():
        project,file,h=line.split()
        p=Path(importlib.util.find_spec(project).origin).parent/file
        assert hashlib.sha256(p.read_bytes()).hexdigest()==h

def readers():
    from fontTools.misc.transform import Transform
    from reportlab.graphics.transform import mmult
    from matplotlib.transforms import Affine2D
    def mpl(a,b):
        # Matplotlib applies left operand first.
        return tuple((Affine2D.from_values(*b)+Affine2D.from_values(*a)).to_values())
    return {'fontTools':lambda a,b:tuple(Transform(*a).transform(b)),
            'reportlab':mmult,'matplotlib':mpl}

def evaluate(mul,ops):
    @lru_cache(30000)
    def read(w):
        if not w:return (1,0,0,1,0,0)
        return tuple(mul(read(w[:-1]),ops[w[-1]]))
    return read

def opaque(f):
    ids={}
    def equal(w):
        key=f(w)
        return ids.setdefault(key,len(ids))
    return equal
