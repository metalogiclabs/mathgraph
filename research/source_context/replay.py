"""Portable exact-expression replay. No claim of original catalog bytes in CI."""
import json,hashlib,gettext,ctypes,locale,tempfile,struct,os
from pathlib import Path
from extract import extract

def mo(item):
    # A controlled translation per form makes the selected index observable.
    k=item['nplurals']
    text=('Content-Type: text/plain; charset=UTF-8\nPlural-Forms: nplurals=%d; plural=%s;\n'%(k,item['source'])).encode()
    rows=[b'',b'unit\0units',text,b'\0'.join(str(i).encode() for i in range(k))]
    header=struct.pack('<7I',0x950412de,0,2,28,44,0,0)
    offsets=b''
    body=b''
    for r in rows:
        offsets+=struct.pack('<2I',len(r),60+len(body))
        body+=r+b'\0'
    return header+offsets+body

def require_native(pinned,expected,answers):
    if not pinned or answers is None or not answers or len(answers)!=len(expected):
        return 'UNKNOWN'
    return 'MATCH' if expected==answers else 'DISAGREE'

def main():
    out=json.load(open('predictions.json'))
    manifest=json.load(open('manifest.json'))
    pins=json.load(open('pins.json'))
    assert set(out)==set(manifest)==set(pins)
    lib=ctypes.CDLL(None)
    lib.dngettext.argtypes=[ctypes.c_char_p]*3+[ctypes.c_ulong]
    lib.dngettext.restype=ctypes.c_char_p
    os.environ['LANGUAGE']='de'
    locale.setlocale(locale.LC_ALL,'de_DE.utf8')
    inputs=list(range(4096))+[65535,65536,999999,1000000,2147483647,4294967295]
    total=0
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)/'de/LC_MESSAGES'
        base.mkdir(parents=True)
        for i,(path,r) in enumerate(out.items()):
            item=manifest[path]
            if item is None:
                assert r['status']=='UNKNOWN'
                continue
            assert r['status']=='CANDIDATE'
            assert r['sha256']==hashlib.sha256(item['source'].encode()).hexdigest()
            name='check'+str(i)
            (base/(name+'.mo')).write_bytes(mo(item))
            lib.bindtextdomain(name.encode(),d.encode())
            m,p=r['cutoff'],r['period']
            vals=[r['outputs'][n if n<m else m+(n-m)%p] for n in inputs]
            fn=gettext.c2py(item['source'])
            assert [int(fn(n)) for n in inputs]==vals
            answers=[int(lib.dngettext(name.encode(),b'unit',b'units',n)) for n in inputs]
            assert require_native(True,vals,answers)=='MATCH'
            assert require_native(True,vals,None)=='UNKNOWN'
            assert require_native(False,vals,answers)=='UNKNOWN'
            answers[-1]+=1
            assert require_native(True,vals,answers)=='DISAGREE'
            total+=1
    print(total,'rule replays',total*len(inputs),'cases per reader')
    assert total==53
if __name__=='__main__':main()
