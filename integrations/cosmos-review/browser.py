from playwright.sync_api import sync_playwright
import json
from cosmos_browser_login import login_to_tool
with sync_playwright() as p:
 b=p.chromium.launch()
 page=b.new_page()
 login_to_tool(page,'http://localhost:2900/tools/tlmviewer/MATHGRAPH/TEST_REVIEW')
 page=page.locator('main').filter(has_text='Choose two CTRF JSON files').last
 page.get_by_text("Try example").click()
 assert '2 of 3' in page.locator('strong').inner_text()
 def load(i,names):
  page.locator('input').nth(i).set_input_files(dict(name='report.json',mimeType='application/json',buffer=json.dumps(dict(results=dict(summary=dict(tests=len(names),passed=len(names)),tests=[dict(name=n,status='passed') for n in names]))).encode()))
 load(0,['A','B']);load(1,['A'])
 page.get_by_text('Missing',exact=True).wait_for(timeout=3000)
 with page.page.expect_download() as d:page.get_by_text('Export review').click()
 assert json.load(open(d.value.path()))['rows'][0]['name']=='B'
 load(1,['A','A']);page.get_by_text('Ambiguous',exact=False).wait_for(timeout=3000)
 assert page.locator('table').count()==0 and page.get_by_text('Export review').is_disabled()
 print('PASS')
