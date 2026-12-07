"""Publish a reviewed native Check report using the existing App transport.

Run only in the trusted publisher job, never in the source-executing job.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time
from .casebook import parse
from .nyx_check import PROFILE, inventory, digest, classify, PANELS, report_markdown
from .claim_profile import profile
from .nyx_obligations import FACETS, OWNER_INPUTS, diagnostics, verdict
from .precision_profile import projection as precision_projection
from .publish_claim_impact import api, APP_ID


def readback_check(endpoint):
 # GitHub may briefly return 404 immediately after creating a check. Retry only
 # this read; never retry POST and accidentally create duplicate publications.
 for attempt in range(3):
  try:
   return api(endpoint)
  except subprocess.CalledProcessError:
   if attempt == 2: raise
   time.sleep(1 << attempt)


def validate(directory, revision):
 report=parse((directory/'report.json').read_bytes())
 if report.get('repository')!='metalogiclabs/nyx' or report.get('profile')!=PROFILE or report.get('requested_revision')!=revision:
  raise ValueError('wrong Check subject')
 expected=inventory();raw=(json.dumps(expected,sort_keys=True,indent=2)+'\n').encode()
 if report.get('inventory')!=expected or (directory/'inventory.json').read_bytes()!=raw:
  raise ValueError('inventory differs from trusted Check capability')
 observation={'revision':revision,'contract_sha256':digest(raw),'claims':{}}
 if not report.get('reason'):
  for panel,names in PANELS.items():
   native=parse((directory/'native'/f'{panel}.json').read_bytes())
   if native.get('panel')!=panel: raise ValueError('native panel changed')
   rows=classify(native.get('returncode'),native.get('stdout',''),names.values())
   for cid,name in names.items():
    observation['claims'][cid]={'status':rows.get(name,'UNKNOWN'),'method':'native Rust selected-test replay',
     'scope':'Frozen finite consumer on recorded nonpremium instrumented source; author-proposed expectation','reference':f'native/{panel}.json'}
 rebuilt=profile(raw,observation,revision=revision)
 if report.get('evidence_profile')!=rebuilt: raise ValueError('claim projection differs from native output')
 extra={} if report.get('reason') else parse((directory/'native/owner_facets.json').read_bytes())
 expected_diagnostics=diagnostics(extra,classify)
 if report.get('precision_profile')!=precision_projection(extra,revision):
  raise ValueError('precision profile differs from native samples and trusted pending profile')
 if report.get('diagnostic_facets')!=expected_diagnostics or report.get('owner_inputs')!=OWNER_INPUTS:
  raise ValueError('diagnostic facets or mission-owner inputs changed')
 statuses=[r['status'] for r in rebuilt['claims'].values()] + [r['status'] for r in expected_diagnostics.values()]
 outcome=verdict(statuses)
 if report.get('status')!=outcome: raise ValueError('Check verdict disagrees with claim outcomes')
 return report


def publish(directory, number, head):
 if not re.fullmatch('[0-9a-f]{40}',head) or number<=0: raise ValueError('exact PR identity required')
 report=validate(directory,head)
 # Native producers cannot grant owner authority. Re-admit only the controller's
 # exact user-delegated development policy in this trusted publication process.
 native_extra=parse((directory/'native/owner_facets.json').read_bytes()) if not report.get('reason') else {}
 report['precision_profile']=precision_projection(native_extra,head,admit_development=True)
 with (directory/'publication-precision-profile.json').open('x') as receipt:
  json.dump({'controller':os.environ.get('GITHUB_SHA'),'run':os.environ['GITHUB_RUN_ID'],
             'subject':head,'precision_profile':report['precision_profile']},receipt,indent=2);receipt.write('\n')
 repository='metalogiclabs/nyx'; endpoint=f'repos/{repository}/pulls/{number}'
 def current():
  pr=api(endpoint)
  return pr['state']=='open' and pr['head']['sha']==head and pr['head']['repo']['full_name']==repository and pr['base']['repo']['full_name']==repository
 if not current(): raise ValueError('PR changed or not a public owned-fork proposal')
 url=f"https://github.com/metalogiclabs/mathgraph/actions/runs/{os.environ['GITHUB_RUN_ID']}"
 summary=report_markdown(report)+'\n[Native receipts and review page]('+url+')'
 # Owner-dependent obligations are visible. This profile never publishes success
 # while intended obligations are unassessed, even if all native probes pass.
 conclusion='failure' if report['status']=='FAIL' else 'neutral' if report['status']=='UNKNOWN' else 'success'
 payload={'name':'MathGraph Check / Nyx export','head_sha':head,'external_id':f'nyx-check:{number}:{head}:{os.environ["GITHUB_RUN_ID"]}',
          'status':'completed','conclusion':conclusion,'details_url':url,
          'output':{'title':report['status']+' · bounded Nyx export obligations','summary':summary}}
 saved=api(f'repos/{repository}/check-runs',method='POST',body=payload)
 check=readback_check(f'repos/{repository}/check-runs/{saved["id"]}')
 if check['app']['id']!=APP_ID or check['head_sha']!=head or check['output']['summary']!=summary:
  raise RuntimeError('App Check readback mismatch')
 return check['html_url']


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--pr',type=int,required=True);p.add_argument('--head',required=True)
 a=p.parse_args();print(publish(a.directory,a.pr,a.head))
if __name__=='__main__':main()
