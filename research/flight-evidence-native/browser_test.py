"""Browser qualification of frozen demo against native-source receipt.
No source data changed; no network access or vehicle interaction in browser.
"""
import json, math
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent
OUT=Path("flight-evidence-results")
native=json.loads((OUT/"native.json").read_text())
cases=native["witnesses_and_controls"]
assert len(cases)==9

def number(page,id):
    return float(page.locator("#"+id).inner_text().replace("°",""))
def rounded_equal(got,expected):
    assert abs(got-expected)<=0.005000001,(got,expected)
def oracle(a,b):
    ar,br=math.radians(a),math.radians(b)
    ax,ay,bx,by=math.cos(ar),math.sin(ar),math.cos(br),math.sin(br)
    return math.degrees(math.atan2(abs(ax*by-ay*bx),ax*bx+ay*by))
def assert_state(page,case,shifted):
    ref=case["ref"]
    meas=case["meas"]+360*shifted
    angle=oracle(ref,meas)
    rounded_equal(number(page,"ref"),ref)
    rounded_equal(number(page,"meas"),meas)
    rounded_equal(number(page,"linear"),abs(meas-ref))
    rounded_equal(number(page,"circular"),angle)
    assert page.locator("#blob").inner_text()==case["blob"]
    assert page.locator("#source").get_attribute("href")==case["source"]
    age="Same message" if case["age"] is None else f'{case["age"]:.3f} ms'
    assert page.locator("#age").inner_text()==age
    assert page.locator("#shift").get_attribute("aria-pressed")==str(bool(shifted)).lower()
    assert "demonstration only" in page.locator("#verdict").inner_text() if shifted else "demonstration only" not in page.locator("#verdict").inner_text()
    assert page.locator("#arc").get_attribute("d").startswith("M ")
    assert math.isclose(angle,case["circular"],abs_tol=1e-8)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),"horizontal overflow"

total=0
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for width,height,label in [(1280,900,"desktop"),(390,844,"mobile")]:
        page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.route("http://**/*",lambda route: route.abort())
        page.route("https://**/*",lambda route: route.abort())
        page.goto((ROOT/"demonstrator.html").as_uri())
        assert page.locator("#sample option").count()==len(cases)
        for idx,case in enumerate(cases):
            page.locator("#sample").select_option(str(idx))
            assert_state(page,case,False); total+=1
            if idx==0 or idx==3:
                page.screenshot(path=str(OUT/f"{label}-{case['stack']}.png"),full_page=True)
            page.locator("#shift").click()
            assert_state(page,case,True); total+=1
            page.locator("#shift").click()
            assert_state(page,case,False); total+=1
        # A new selection restores the original encoding.
        page.locator("#shift").click()
        page.locator("#sample").select_option("0")
        assert_state(page,cases[0],False); total+=1
        page.close()
    browser.close()
assert not errors,errors
assert total==56,total
report={"browser":"Chromium","viewport_sizes":[[1280,900],[390,844]],"cases":len(cases),"view_states_checked":total,"page_errors":errors,"network":"HTTP(S) blocked; local HTML only"}
(OUT/"browser.json").write_text(json.dumps(report,indent=2))
print("PASS_BROWSER",json.dumps(report),flush=True)
