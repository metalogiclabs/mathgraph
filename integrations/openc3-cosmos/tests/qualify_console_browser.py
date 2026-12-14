"""Clean native COSMOS browser journey, not a mocked DOM or direct API injection."""
import os
from pathlib import Path
import time
from playwright.sync_api import sync_playwright, expect
from cosmos_browser_login import login_to_tool

base = 'http://localhost:2900/tools/tlmviewer/MATHGRAPH/ASSURANCE_DEMO'
receipt = Path(os.environ['RUNNER_TEMP']) / 'mathgraph-console-browser.log'
shots = receipt.parent / 'mathgraph-console-screens'
shots.mkdir(exist_ok=True)
start = time.monotonic()


def mark(text):
    with receipt.open('a') as log:
        log.write(text + '\n')
    print(text, flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    page = context.new_page()
    try:
        login_to_tool(page, base)
        panel = page.locator('[data-test="mathgraph-console"]')
        panel.wait_for(state='visible', timeout=90000)
        state = panel.locator('[data-test="mathgraph-effective"]')
        reason = panel.locator('[data-test="mathgraph-reason"]')
        expect(state).to_have_text('UNKNOWN', timeout=15000)
        mark('INITIAL UNKNOWN')

        for button, expected, explanation, filename in [
            ('Start / baseline','PASS','Supporting evidence is available','01-pass'),
            ('Introduce violation','FAIL','Frame identity and mixed-frame rejection failed','02-fail'),
            ('Withdraw evidence','UNKNOWN','Filtered-frame evidence was withdrawn','03-withdrawn'),
            ('Restore evidence','PASS','Admissible synthetic evidence restored','04-restored'),
        ]:
            page.get_by_role('button', name=button, exact=True).click()
            expect(state).to_have_text(expected, timeout=25000)
            expect(reason).to_contain_text(explanation, timeout=25000)
            if button == 'Withdraw evidence':
                expect(panel.locator('[data-test="mathgraph-claim-0"]')).to_have_text('PASS')
                expect(panel.locator('[data-test="mathgraph-claim-1"]')).to_have_text('PASS')
                expect(panel.locator('[data-test="mathgraph-claim-2"]')).to_have_text('UNKNOWN')
            panel.screenshot(path=str(shots / (filename+'.png')))
            mark(button + ' ' + expected)
            if button == 'Start / baseline':
                elapsed = time.monotonic()-start
                mark('FIRST_PASS_SECONDS %.3f' % elapsed)
                if elapsed > 120:
                    raise RuntimeError('First meaningful PASS exceeded 120 seconds')

        # Raw telemetry remains PASS; the browser must independently withdraw it.
        # Hold beyond Core 7.6's ten unchanged polls plus the three-second watchdog.
        restored_ms = int(panel.get_attribute('data-observation-issued-ms'))
        for _ in range(20):
            page.wait_for_timeout(500)
            if state.inner_text() != 'PASS' or int(panel.get_attribute('data-observation-issued-ms')) != restored_ms:
                raise AssertionError('Restoration changed before expiry: ' + reason.inner_text())
        mark('UNCHANGED READBACK PASS')
        expect(state).to_have_text('UNKNOWN', timeout=25000)
        expect(reason).to_contain_text('expired', timeout=5000)
        panel.screenshot(path=str(shots / '05-expired.png'))
        mark('PUBLISHER EXPIRY UNKNOWN')

        page.get_by_role('button', name='Start / baseline', exact=True).click()
        expect(state).to_have_text('PASS', timeout=25000)
        expect(reason).to_contain_text('Supporting evidence is available', timeout=25000)
        expect(panel).to_have_attribute('data-observation-reason', 'SYNTHETIC_BASELINE')
        baseline_issued = int(panel.get_attribute('data-observation-issued-ms'))
        if baseline_issued <= 0:
            raise AssertionError('Missing baseline observation identity')
        mark(f'SECOND BASELINE issued_ms={baseline_issued}')
        context.set_offline(True)
        expect(state).to_have_text('UNKNOWN', timeout=7000)
        expect(reason).to_contain_text('No fresh browser readback', timeout=5000)
        expect(panel).to_have_attribute('data-observation-reason', 'MONITOR_STALE')
        expect(panel).to_have_attribute('data-observation-issued-ms', '')
        mark('BROWSER POLL LOSS UNKNOWN')
        context.set_offline(False)

        # A recovered browser readback is not a new evidence publication.
        expect(state).to_have_text('PASS', timeout=25000)
        expect(reason).to_contain_text('Supporting evidence is available', timeout=25000)
        expect(panel).to_have_attribute('data-observation-reason', 'SYNTHETIC_BASELINE')
        expect(panel).to_have_attribute('data-observation-issued-ms', str(baseline_issued))
        panel.screenshot(path=str(shots / '06-reconnected-baseline.png'))
        mark(f'BROWSER CONNECTIVITY RECOVERED BASELINE issued_ms={baseline_issued}')

        # Only now request restoration. Require the exact newly issued stage,
        # not an already-valid PASS or the identical human-readable wording
        # of the earlier synthetic restored stage.
        page.get_by_role('button', name='Restore evidence', exact=True).click(timeout=25000)
        expect(state).to_have_text('PASS', timeout=25000)
        expect(reason).to_contain_text('Admissible synthetic evidence restored', timeout=25000)
        expect(panel).to_have_attribute('data-observation-reason', 'SYNTHETIC_FRESH', timeout=25000)
        restored_issued = int(panel.get_attribute('data-observation-issued-ms'))
        if restored_issued <= baseline_issued:
            raise AssertionError('Restoration did not issue a newer observation')
        for index in range(3):
            expect(panel.locator(f'[data-test="mathgraph-claim-{index}"]')).to_have_text('PASS')
        panel.screenshot(path=str(shots / '07-reconnected-restored.png'))
        mark(f'BROWSER RECOVERY PASS SYNTHETIC_FRESH issued_ms={restored_issued}')
        elapsed = time.monotonic()-start
        mark('JOURNEY_SECONDS %.3f' % elapsed)
        if elapsed > 300:
            raise RuntimeError('Scripted journey exceeded 300 seconds')

        page.goto(base.replace('ASSURANCE_DEMO','ASSURANCE_RECORDED'), wait_until='domcontentloaded')
        expect(page.locator('[data-test="mathgraph-effective"]')).to_have_text('UNKNOWN', timeout=60000)
        mark('RECORDED MODE NOT POPULATED BY DEMO')
    finally:
        context.close()
        browser.close()
