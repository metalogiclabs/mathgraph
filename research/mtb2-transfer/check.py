"""Use series 13 through 24 of distinct static text links in UIUC Vol 1 document order.
Static single two-blade assumption. WAPE <=20% per file. No fitting.
"""
from html.parser import HTMLParser
import urllib.request as u, urllib.parse as url, hashlib, json, math, pathlib
from decimal import Decimal as D
class Links(HTMLParser):
    def handle_starttag(self,tag,attrs):
        href=dict(attrs).get('href','')
        if tag=='a' and 'static' in href.lower() and href.lower().endswith('.txt'):
            links.append(url.urljoin(page,href))
page='https://m-selig.ae.illinois.edu/props/volume-1/propDB-volume-1.html'
import zipfile,io
blob=u.urlopen('https://m-selig.ae.illinois.edu/props/download/UIUC-propDB.zip',timeout=120).read()
print("RESULT archive",len(blob),hashlib.sha256(blob).hexdigest(),blob[:4])
z=zipfile.ZipFile(io.BytesIO(blob))
files=[]
for name in 'apcsf_10x7 apcsf_11x3.8 apcsf_11x4.7 apcsf_11x7 apcsp_7x6 apcsp_7x9 apcsp_8x4 apcsp_8x5 apcsp_8x6 apcsp_8x7 apcsp_8x8 apcsp_8x9'.split():
    hits=[k for k in z.namelist() if k.split('/')[-1].lower().startswith(name+'_static_') and 'volume-1/data/' in k.lower() and k.endswith('.txt')]
    assert len(hits)==1,(name,hits,[k for k in z.namelist() if '7x6_static_' in k][:6])
    files.append(hits[0])
c=0.0058930841440189155
out=[]
for link in files:
    raw=z.read(link)
    lines=raw.decode('latin1').strip().splitlines()
    assert lines[0].lower().split()[:2]==['rpm','ct'],lines[0]
    ct=[float(x.split()[1]) for x in lines[1:] if x.strip()]
    pred=c*math.pi**3/4
    w=sum(abs(v-pred) for v in ct)/sum(map(abs,ct))
    # Independent scalar check in disk convention, separate decimal parser
    pi=D('3.141592653589793238462643383279')
    alt=[D(line.split()[1].decode('ascii'))*4/pi**3 for line in raw.splitlines()[1:] if line.strip()]
    assert len(alt)==len(ct)
    assert math.isclose(w,sum(abs(v-D(str(c))) for v in alt)/sum(map(abs,alt)),rel_tol=1e-11)
    out.append([link,hashlib.sha256(raw).hexdigest(),len(ct),w,sum(abs(v-pred) for v in ct),sum(map(abs,ct))])
    print('RESULT',link,len(ct),w)
json.dump(out,open('external.json','w'))
print('RESULT pooled',sum(x[4] for x in out)/sum(x[5] for x in out),sum(x[2] for x in out),sum(x[3]<=.2 for x in out))
