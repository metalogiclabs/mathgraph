"""Native COSMOS Core authentication using the pinned upstream browser entry.

Use the same first navigation as upstream playwright/tests/global.setup.ts.
Do not inject tokens, bypass the login form, or suppress qualification failures.
Only non-secret structural/transport diagnostics are retained on failure.
"""
import os
from collections import Counter
from urllib.parse import urlsplit

from playwright.sync_api import expect

ORIGIN = "http://localhost:2900"
ENTRY = ORIGIN + "/tools/cmdtlmserver"


def login_to_tool(page, url):
    parts = urlsplit(url)
    if (parts.scheme, parts.netloc) != ("http", "localhost:2900") or not parts.path.startswith("/tools/"):
        raise ValueError("Qualification only supports the isolated local COSMOS tool")
    failures = Counter()

    def asset_group(raw_url):
        path = urlsplit(raw_url).path
        if path == "/openc3-api/map.json":
            return "tool-import-map"
        if path == "/js/importmap.json":
            return "shared-import-map"
        if path.startswith("/js/"):
            return "shell-js"
        if path.startswith("/tools/"):
            return "tool"
        return "other"

    def response_received(response):
        if response.status >= 400:
            failures["http_%s_%s" % (response.status, asset_group(response.url))] += 1

    def request_failed(request):
        failures["request_failed_" + asset_group(request.url)] += 1

    def page_error(error):
        # Record an error class, never its message, stack or embedded URL.
        name = getattr(error, "name", "")
        kind = name if name in {"SyntaxError", "TypeError", "ReferenceError", "RangeError", "Error"} else "other"
        failures["js_" + kind] += 1

    def console_message(message):
        if message.type == "error":
            # Only fixed classifications, no console text or credentials.
            msg = message.text.lower()
            for needle, category in [
                ("content security policy", "csp"),
                ("systemjs", "systemjs"),
                ("import map", "import_map"),
                ("failed to fetch", "fetch"),
                ("syntaxerror", "syntax"),
            ]:
                if needle in msg:
                    failures["console_" + category] += 1
                    break
            else:
                failures["console_other"] += 1

    page.on("response", response_received)
    page.on("requestfailed", request_failed)
    page.on("pageerror", page_error)
    page.on("console", console_message)
    password = page.locator('[data-test="new-password"] input[type="password"], input[data-test="new-password"][type="password"]')
    submit = page.get_by_role("button", name="Login", exact=True)
    stage = "upstream tool entry"
    try:
        response = page.goto(ENTRY, wait_until="domcontentloaded", timeout=90000)
        print("MATHGRAPH_BROWSER_ENTRY_HTTP", response.status if response else "no response", flush=True)
        stage = "native login form"
        expect(password).to_be_visible(timeout=90000)
        expect(submit).to_be_visible(timeout=15000)
        expect(page.locator('[data-test="confirm-password"]')).to_have_count(0)
        password.fill(os.environ["OPENC3_API_PASSWORD"])
        stage = "native login submission"
        submit.click()
        stage = "authenticated native tool"
        page.wait_for_url(ENTRY, timeout=90000)
        expect(page.locator(".v-app-bar")).to_contain_text("CmdTlmServer", timeout=30000)
        print("MATHGRAPH_BROWSER_LOGIN PASS", flush=True)
        stage = "installed telemetry viewer navigation"
        response = page.goto(url, wait_until="domcontentloaded", timeout=90000)
        if response is None or not response.ok:
            raise RuntimeError("Native viewer navigation did not return success")
        page.wait_for_url(url, timeout=90000)
        expect(page.locator(".v-app-bar")).to_contain_text("Telemetry Viewer", timeout=30000)
    except Exception:
        try:
            structural = page.evaluate("""() => ({
                shell: !!document.querySelector('#openc3-main'),
                mountedChildren: document.querySelector('#openc3-main')?.childElementCount || 0,
                openC3Title: document.title === 'OpenC3',
                system: typeof System !== 'undefined',
                scripts: document.scripts.length,
                passwordInputs: document.querySelectorAll('input[type=password]').length
            })""")
        except Exception:
            structural = {"unavailable": True}
        print("MATHGRAPH_BROWSER_LOGIN_FAILED", stage,
              "path=" + urlsplit(page.url).path,
              "password_fields=" + str(password.count()),
              "login_buttons=" + str(submit.count()),
              "shell=" + repr(structural),
              "failures=" + repr(dict(failures)), flush=True)
        raise
    finally:
        page.remove_listener("response", response_received)
        page.remove_listener("requestfailed", request_failed)
        page.remove_listener("pageerror", page_error)
        page.remove_listener("console", console_message)
