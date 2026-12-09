"""Fresh browser after CLI upgrade; no stored session or direct telemetry writes."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from cosmos_browser_login import login_to_tool
with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width':1440,'height':1000})
    page = context.new_page()
    try:
        login_to_tool(page, 'http://localhost:2900/tools/tlmviewer/MATHGRAPH/ASSURANCE_DEMO')
        panel = page.locator('[data-test="mathgraph-console"]')
        panel.wait_for(state='visible', timeout=90000)
        state = panel.locator('[data-test="mathgraph-effective"]')
        expect(state).to_have_text('UNKNOWN', timeout=15000)
        page.get_by_role('button', name='Start / baseline', exact=True).click()
        expect(state).to_have_text('PASS', timeout=25000)
        expect(panel.locator('[data-test="mathgraph-reason"]')).to_contain_text('Supporting evidence is available')
        panel.screenshot(path=str(Path(os.environ['RUNNER_TEMP'])/'mathgraph-console-screens/upgrade-pass.png'))
        print('MATHGRAPH_UPGRADE_BROWSER UNKNOWN PASS', flush=True)
    finally:
        context.close()
        browser.close()
