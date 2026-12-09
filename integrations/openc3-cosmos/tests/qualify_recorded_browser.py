"""Native recorded-console browser lifecycle; coordination contains no credentials."""
import os
from pathlib import Path
import time
from playwright.sync_api import sync_playwright, expect
from cosmos_browser_login import login_to_tool

control = Path(os.environ['MATHGRAPH_BROWSER_CONTROL'])
shots = Path(os.environ['RUNNER_TEMP']) / 'mathgraph-console-screens'
shots.mkdir(exist_ok=True)
stages = [
    ('EMPTY', 'UNKNOWN', None),
    ('PASS', 'PASS', 'Recorded claim evidence accepted'),
    ('CREDENTIAL_WITHDRAWN', 'UNKNOWN', 'Current supporting authority is unavailable'),
    ('CREDENTIAL_RESTORED', 'PASS', 'Recorded claim evidence accepted'),
    ('MONITOR_STOPPED', 'UNKNOWN', 'Supporting observation expired'),
    ('MONITOR_RESTARTED', 'PASS', 'Recorded claim evidence accepted'),
    ('PUBLISHER_STOPPED', 'UNKNOWN', 'Supporting observation expired'),
    ('PUBLISHER_RESTORED', 'PASS', 'Recorded claim evidence accepted'),
]
with sync_playwright() as p:
    browser = p.chromium.launch()
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    page = context.new_page()
    try:
        login_to_tool(page, 'http://localhost:2900/tools/tlmviewer/MATHGRAPH/ASSURANCE_RECORDED')
        panel = page.locator('[data-test="mathgraph-console"]')
        panel.wait_for(state='visible', timeout=90000)
        state = panel.locator('[data-test="mathgraph-effective"]')
        reason = panel.locator('[data-test="mathgraph-reason"]')
        for index, (stage, expected, explanation) in enumerate(stages):
            until = time.monotonic() + 150
            while not (control / (stage+'.request')).exists():
                if time.monotonic() >= until:
                    raise RuntimeError('No request for '+stage)
                page.wait_for_timeout(250)
            try:
                expect(state).to_have_text(expected, timeout=25000)
            except AssertionError:
                # Diagnose stale/missing/malformed display evidence without
                # weakening the verdict gate or recording any credentials.
                print('MATHGRAPH_RECORDED_BROWSER_FAILURE', stage,
                      'expected='+expected,
                      'actual='+state.inner_text(),
                      'reason='+str(panel.get_attribute('data-observation-reason')),
                      'issued_ms='+str(panel.get_attribute('data-observation-issued-ms')),
                      'browser_now_ms='+str(page.evaluate('Date.now()')), flush=True)
                panel.screenshot(path=str(shots / ('recorded-failure-'+stage.lower()+'.png')))
                raise
            if explanation:
                expect(reason).to_contain_text(explanation, timeout=25000)
            if expected == 'PASS':
                for name, env in [('Revision: ', 'MATHGRAPH_TEST_REVISION'),
                                  ('Contract: ', 'MATHGRAPH_TEST_CONTRACT'),
                                  ('Event: ', 'MATHGRAPH_TEST_HEAD')]:
                    expect(panel).to_contain_text(name + os.environ[env])
            else:
                expect(panel).not_to_contain_text('Event: ')
                for i in range(3):
                    expect(panel.locator('[data-test="mathgraph-claim-%d"' % i + ']')).to_have_text('UNKNOWN')
            panel.screenshot(path=str(shots / ('recorded-%02d-%s.png' % (index,stage.lower()))))
            print('MATHGRAPH_RECORDED_BROWSER %s %s' % (stage, expected), flush=True)
            (control / (stage+'.ack')).write_text(expected+'\n')
    finally:
        context.close()
        browser.close()
