import hashlib,io,json,struct,re
from pathlib import Path
def extract(path,sha):
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('subject identity')
    endian='<' if data[:4]==bytes.fromhex('de120495') else '>'
    magic,rev,n,a,b=struct.unpack_from(endian+'5I',data)
    assert magic==0x950412de
    def get(pos):
        size,start=struct.unpack_from(endian+'2I',data,pos)
        return data[start:start+size]
    assert get(a)==b''
    match=re.search(rb'^Plural-Forms:\s*nplurals\s*=\s*([0-9]+)\s*;\s*plural\s*=\s*([^;\r\n]+)',get(b),re.M|re.I)
    if not match:return None,None
    count=int(match[1])
    source=match[2].decode('ascii').strip()
    pair=None
    for j in range(1,n):
        original=get(a+8*j).split(b'\0')
        forms=get(b+8*j).split(b'\0')
        if len(original)==2 and len(forms)==count and len(set(forms))==count and all(forms) and not set(forms)&set(original) and b'\x04' not in original[0]:
            pair=(original,forms)
            break
    return dict(source=source,sha256=hashlib.sha256(source.encode()).hexdigest(),nplurals=count),pair
if __name__=='__main__':
    pins=json.load(open('pins.json'))
    result={p:extract(p,s)[0] for p,s in pins.items()}
    Path('manifest.json').write_text(json.dumps(result,indent=2))
