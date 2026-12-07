"""Browser qualification of the real service; Playwright is a test-only dependency."""
import argparse
import json
import secrets
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from test_assurance_service import AssuranceServiceTests
from mathgraph_check.assurance_service import make_server


def run(receipt, screenshot):
    fixture = AssuranceServiceTests()
    fixture.setUp()
    server = make_server(fixture.db, secrets.token_urlsafe(32), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        first = fixture.baseline()
        (fixture.root / "index").write_text("west")
        fixture.commit("browser fixture regression")
        fixture.store.append("consumer", "main", fixture.payload(first["id"]))
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1200, "height": 950})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.locator("#project").fill("consumer")
            page.locator("#token").fill(fixture.creds["read_token"])
            page.locator("#load").click()
            page.locator("#summary").wait_for(state="visible")
            assert page.locator("#verdict").inner_text().startswith("FAIL")
            assert page.locator("#claims article").count() == 3
            assert page.locator("#claims .FAIL").count() == 1
            assert page.locator("#claims .PASS").count() == 2
            assert page.locator("#timeline article").count() == 2
            page.locator("#compare").click()
            expect(page.locator("#difference")).to_contain_text("west")
            page.get_by_text("Export and inspect current record", exact=True).click()
            with page.expect_download() as downloaded:
                page.locator("#export").click()
            exported = json.loads(Path(downloaded.value.path()).read_text())
            assert len(exported["events"]) == 2
            page.get_by_text("Export and inspect current record", exact=True).click()
            page.screenshot(path=str(screenshot), full_page=True)
            page.locator("#revision").fill("f" * 40)
            page.locator("#load").click()
            expect(page.locator("#verdict")).to_contain_text("UNKNOWN")
            assert page.locator("#claims .UNKNOWN").count() == 3
            page.set_viewport_size({"width": 390, "height": 844})
            overflow = page.evaluate("""() => [...document.querySelectorAll('body *')]
                .filter(e => e.getBoundingClientRect().right > innerWidth + 1)
                .map(e => ({tag:e.tagName,id:e.id,right:e.getBoundingClientRect().right}))""")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), overflow
            page.locator("#token").fill("incorrect-read-credential")
            page.locator("#load").click()
            expect(page.locator("#message")).to_contain_text("credential")
            assert page.locator("#summary").is_hidden()
            assert not errors, errors
            browser.close()
        result = {"status": "PASS", "claims": 3, "failing_claims": 1,
                  "history_events": 2, "comparison": "PASS", "export": "PASS",
                  "unmeasured_revision": "UNKNOWN", "unauthorized_read": "REJECTED",
                  "mobile_horizontal_overflow": False, "page_errors": errors}
        receipt.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result))
    finally:
        server.shutdown()
        server.server_close()
        fixture.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--screenshot", type=Path, required=True)
    args = parser.parse_args()
    run(args.receipt, args.screenshot)
