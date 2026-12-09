"""Authenticate through the native COSMOS Core 7.4.1 login screen.

The login component's data-test identifier is stable even if Vuetify's
accessible name changes. Navigate to the native login route explicitly instead
of requiring an unauthenticated tool to mount before it redirects.
"""
import os
from urllib.parse import quote, urlsplit

from playwright.sync_api import expect


def login_to_tool(page, url):
    parts = urlsplit(url)
    if (parts.scheme, parts.netloc) != ("http", "localhost:2900") or not parts.path.startswith("/tools/"):
        raise ValueError("Qualification only supports the isolated local COSMOS tool")
    destination = parts.path + (("?" + parts.query) if parts.query else "")
    login_url = "http://localhost:2900/login?redirect=" + quote(destination, safe="/")
    password = page.locator('[data-test="new-password"] input[type="password"], input[data-test="new-password"][type="password"]')
    submit = page.get_by_role("button", name="Login", exact=True)
    stage = "navigation"
    try:
        response = page.goto(login_url, wait_until="domcontentloaded", timeout=90000)
        print("MATHGRAPH_BROWSER_LOGIN_HTTP", response.status if response else "no response", flush=True)
        stage = "native login form"
        expect(password).to_be_visible(timeout=90000)
        expect(submit).to_be_visible(timeout=15000)
        # A password-creation/reset form is not a successful authentication.
        expect(page.locator('[data-test="confirm-password"]')).to_have_count(0)
        password.fill(os.environ["OPENC3_API_PASSWORD"])
        stage = "native login submission"
        submit.click()
        stage = "authenticated tool redirect"
        page.wait_for_url(url, timeout=90000)
        print("MATHGRAPH_BROWSER_LOGIN PASS", flush=True)
    except Exception:
        # No DOM, credential, storage, headers or response bodies in diagnostics.
        print("MATHGRAPH_BROWSER_LOGIN_FAILED", stage,
              "path=" + urlsplit(page.url).path,
              "password_fields=" + str(password.count()),
              "login_buttons=" + str(submit.count()), flush=True)
        raise
