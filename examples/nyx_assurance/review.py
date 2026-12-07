"""Check the real service UI over the native demo's retained database."""
import argparse
import json
from pathlib import Path
import secrets
import threading

from mathgraph_check.assurance_service import make_server


def run(directory, screenshot):
    from playwright.sync_api import expect, sync_playwright

    credentials = json.loads((directory / "review-private.json").read_text())
    qualified = json.loads((directory / "qualification.json").read_text())
    server = make_server(directory / "assurance.sqlite", secrets.token_urlsafe(32), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 1000})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.locator("#project").fill(credentials["project"])
            page.locator("#token").fill(credentials["read_token"])
            page.locator("#load").click()
            expect(page.locator("#verdict")).to_contain_text("PASS")
            expect(page.locator("#claims .PASS")).to_have_count(3)
            expect(page.locator("#timeline article")).to_have_count(5)
            page.locator("#before").select_option(qualified["milestones"]["baseline"]["event"])
            page.locator("#after").select_option(qualified["milestones"]["historical-regression"]["event"])
            page.locator("#compare").click()
            expect(page.locator("#difference")).to_contain_text("filtered-frame")
            expect(page.locator("#difference")).to_contain_text("FAIL")
            expect(page.locator("#difference")).to_contain_text("unchanged")
            # Credentials in a screenshot are unnecessary, even for a local read-only trial.
            page.locator("#token").fill("")
            page.screenshot(path=str(screenshot), full_page=True)
            page.locator("#token").fill(credentials["read_token"])
            page.locator("#revision").fill("f" * 40)
            page.locator("#load").click()
            expect(page.locator("#verdict")).to_contain_text("UNKNOWN")
            expect(page.locator("#claims .UNKNOWN")).to_have_count(3)
            if errors:
                raise AssertionError(errors)
            browser.close()
        receipt = {"status": "PASS", "native_claims": 3, "history_events": 5,
                   "historical_comparison": "PASS", "unmeasured_revision": "UNKNOWN", "page_errors": errors}
        (directory / "browser-qualification.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps(receipt))
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--screenshot", type=Path, required=True)
    args = parser.parse_args()
    run(args.directory.resolve(), args.screenshot.resolve())
