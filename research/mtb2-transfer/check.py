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
links=[]
for suffix in ('','?volume=1'):
    links.clear()
    html=u.urlopen(u.Request(page+suffix,headers={'User-Agent':'Mozilla/5.0'}),timeout=45).read().decode('latin1')
    Links().feed(html)
    print('RESULT index',len(html),len(set(links)),html[:70])
    if len(set(links))>=24:break
files=list(dict.fromkeys(links))[12:24]
assert len(files)==12,files
c=0.0058930841440189155
out=[]
for link in files:
    assert link.startswith('https://m-selig.ae.illinois.edu/')
    raw=u.urlopen(link,timeout=40).read()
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
