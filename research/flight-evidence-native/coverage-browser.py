import math,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
OUT=Path("flight-coverage-results")
source=json.loads((ROOT/"coverage-receipt.json").read_text())["results"]
actual=json.loads((OUT/"native-coverage.json").read_text())["nativeResults"]
assert len(actual)==len(source)==2
errors=[];states=0

def number(page,id):
    return float(page.locator(id).inner_text().replace(" m/s",""))
def check(page,s,w,mode,T):
    m=w["augmentedMax"] if mode=="global" else w["trackMax"]
    assert abs(number(page,"#track")-m)<=0.000050001
    assert abs(number(page,"#full")-w["sourceMax"])<=0.000050001
    naive="REFUTED" if m>T else "PASS (naive)"
    guard="REFUTED" if m>T else "SUPPORTED" if w["k"]==w["n"] or (mode=="global" and s["globalMax"]<=T) else "UNKNOWN"
    oracle="REFUTED" if w["sourceMax"]>T else "SUPPORTED"
    assert page.locator("#naiveText").inner_text()==naive
    assert page.locator("#guardText").inner_text()==guard
    assert page.locator("#oracleText").inner_text()==oracle
    assert page.locator("#blob").inner_text()==s["sha"]
    assert page.locator("#bars .rowwin").count()==10
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for width,height,label in [(1280,900,"desktop"),(390,844,"mobile")]:
        page=browser.new_page(viewport={"width":width,"height":height})
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("http://**/*",lambda r:r.abort())
        page.route("https://**/*",lambda r:r.abort())
        page.goto((ROOT/"coverage-demo.html").as_uri())
        for i,s in enumerate(actual):
            page.locator("#stack").select_option(str(i))
            for w in s["windows"]:
                page.locator("#window").select_option(str(w["j"]))
                for mode in ("track","global"):
                    page.locator("#scope").select_option(mode)
                    m=w["augmentedMax"] if mode=="global" else w["trackMax"]
                    middle=(m+w["sourceMax"])/2 if m<w["sourceMax"] else w["sourceMax"]+1e-5
                    for T in (0,middle,w["sourceMax"]+1e-5,s["globalMax"]+1e-5):
                        page.locator("#threshold").fill(str(T))
                        check(page,s,w,mode,T)
                        states+=1
            best=max(s["windows"],key=lambda w:w["remainingBlindWidth"])
            page.locator("#window").select_option(str(best["j"]))
            page.locator("#scope").select_option("global")
            page.locator("#example").click()
            T=float(page.locator("#threshold").input_value())
            check(page,s,best,"global",T)
            assert page.locator("#guardText").inner_text()=="UNKNOWN"
            assert page.locator("#oracleText").inner_text()=="REFUTED"
            page.screenshot(path=str(OUT/f"{label}-{s['stack']}.png"),full_page=True)
            states+=1
        page.close()
    browser.close()
assert states==324 and not errors,(states,errors)
report={"states":states,"page_errors":errors,"viewports":[[1280,900],[390,844]],"network":"Blocked HTTP(S)","native_source_reconciled":True}
(OUT/"browser.json").write_text(json.dumps(report,indent=2))
print("COVERAGE_BROWSER",json.dumps(report),flush=True)
