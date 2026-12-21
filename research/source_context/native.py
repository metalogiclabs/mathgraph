import ctypes,locale,os,json,io,gettext,hashlib
from pathlib import Path
from extract import extract
pins=json.load(open('pins.json'))
source=json.load(open('manifest.json'))
out=json.load(open('predictions.json'))
lib=ctypes.CDLL(None)
lib.dngettext.argtypes=[ctypes.c_char_p]*3+[ctypes.c_ulong]
lib.dngettext.restype=ctypes.c_char_p
lib.bindtextdomain(b'inkscape',b'/usr/share/locale')
cases=list(range(4096))+[65535,65536,999999,1000000,2147483647,4294967295]
report={}
for path,h in pins.items():
    obj,pair=extract(path,h)
    assert obj==source[path]
    rec=out[path]
    lang=path.split('/')[-3]
    if rec['status']!='CANDIDATE':
        report[lang]=dict(status='UNKNOWN',reason=rec['reason'])
        continue
    assert rec['sha256']==obj['sha256']
    m,p=rec['cutoff'],rec['period']
    expected=[rec['outputs'][n if n<m else m+(n-m)%p] for n in cases]
    assert max(expected)<obj['nplurals']
    data=Path(path).read_bytes()
    assert hashlib.sha256(data).hexdigest()==h
    native=gettext.GNUTranslations(io.BytesIO(data))
    values=[int(native.plural(n)) for n in cases]
    assert values==expected,(path,next(i for i,(a,b) in enumerate(zip(values,expected)) if a!=b))
    report[lang]=dict(status='PYTHON',cases=len(cases),answers=hashlib.sha256(bytes(values)).hexdigest())
    if not pair:continue
    ids,forms=pair
    os.environ['LANGUAGE']=lang
    locale.setlocale(locale.LC_ALL,'C')
    locale.setlocale(locale.LC_ALL,'de_DE.utf8')
    rows=[lib.dngettext(b'inkscape',*ids,n) for n in cases]
    if all(x in ids for x in rows):continue
    assert rows==[forms[j] for j in expected],(lang,[(n,j,forms.index(x) if x in forms else -1) for n,j,x in zip(cases,expected,rows) if x!=forms[j]][:3])
    report[lang]['status']='BOTH'
Path('native.json').write_text(json.dumps(report,indent=2))
print('catalogs',len(report),'cases',len(cases),'C+Python',sum(r['status']=='BOTH' for r in report.values()))
print('exceptions',[(k,r['status']) for k,r in report.items() if r['status']!='BOTH'])
