"""Finite Nyx Check capability, using existing native probes and claim profiles.

The root must be a clean disposable checkout. No model, credentials or submitted
checker is used. Unsupported source scope and incomplete execution stay UNKNOWN.
"""
from __future__ import annotations
import argparse
import hashlib
import html
from importlib.resources import files
import json
from pathlib import Path
import re
import shutil
import subprocess

from . import nyx_native as native
from .casebook import parse
from .claim_profile import profile
from .nyx_obligations import FACETS, OWNER_INPUTS, diagnostics, verdict
from .precision_profile import projection as precision_projection

PROFILE = 'nyx-export-v1'
ASSETS = files('mathgraph_check').joinpath('data/nyx')
PANELS = {
 'export_contract': {
  'frame-homogeneous': 'original::uniform_frame_round_trip_preserves_frames_and_coordinates',
  'frame-mixed': 'original::mixed_frames_must_be_preserved_or_explicitly_rejected',
  'frame-selected': 'original::filtered_export_uses_the_frame_of_the_selected_rows',
  'fields': 'selected_fields_are_honored', 'metadata': 'user_metadata_is_retained',
  'filename-timestamp': 'enabled_timestamp_changes_filename',
  'range-without-step': 'range_without_step_preserves_stored_epochs'},
 'roundtrip': {name: name for name in (
  'all_axes_nonzero_two_rows','fractional_utc_epoch','fixed_earth_frame','three_distinct_rows',
  'hundred_distinct_rows','large_and_small_finite_components','pre_unix_epoch',
  'filtered_last_row_of_mixed_frames','unfiltered_mixed_frames_refused')},
 'epoch_fidelity': {
  'ordinary-nanoseconds': 'ordinary_export_preserves_nanosecond_epochs_and_coordinates',
  'ric-nanoseconds': 'ric_difference_export_preserves_nanosecond_epochs',
  'legacy-six-digits': 'legacy_six_digit_parquet_remains_readable'}}
UNASSESSED = {
 'mission-precision-budget': 'The mission owner approves the epoch precision budget and its consequence.',
 'propagated-physics': 'The applicable propagation accuracy requirement is satisfied.',
 'mass-and-attitude': 'Applicable mass and attitude state preservation requirements are satisfied.',
 'nonfinite-input-policy': 'The owner-defined nonfinite input and failure policy is satisfied.',
 'mission-runtime-binding': 'Mission signal, frame, clock and runtime-monitor bindings preserve the agreed requirement.'}


def digest(raw):
 return hashlib.sha256(raw).hexdigest()


def validate_source_scope(changed, read_blob):
 """Permit the retained precision regression only at its exact qualified bytes.

 Subject tests are not executed by the independent consumer. Recording this one
 matching fixture does not authorize arbitrary dependency or test changes.
 """
 retained = {}
 for path in changed:
  if path == native.EXPORTER or path == 'README.md' or path.startswith('docs/'):
   continue
  if path == 'nyx-core/tests/parquet_epoch_fidelity.rs':
   raw = read_blob(path)
   if raw == ASSETS.joinpath('epoch_fidelity.rs').read_bytes():
    retained[path] = digest(raw)
    continue
  raise ValueError('unsupported changed dependency scope; no result transferred from the frozen consumer')
 return retained


def inventory():
 claims = {cid: {'expectation': name.replace('_', ' '), 'test': name, 'panel': panel}
           for panel, names in PANELS.items() for cid, name in names.items()}
 claims.update({cid: {'expectation': text, 'next_check': 'Owner review and a separately qualified witness are required.'}
                for cid, text in UNASSESSED.items()})
 return {'schema': 'mathgraph.nyx-check-inventory.v1', 'profile': PROFILE,
         'status': 'AUTHOR_PROPOSED_NOT_OWNER_RATIFIED', 'claims': claims,
         'boundary': 'Finite author-proposed native expectations plus explicit unassessed placeholders. This is not a complete mission requirement inventory.'}


def classify(returncode, stdout, names):
 """All selected names, the aggregate count and process exit must agree."""
 found = re.findall(r'^test ([a-zA-Z0-9_:]+) \.\.\. (ok|FAILED)$', stdout, re.M)
 summaries = re.findall(r'^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed;', stdout, re.M)
 passed, failed = sum(v == 'ok' for _, v in found), sum(v == 'FAILED' for _, v in found)
 complete = (sorted(k for k, _ in found) == sorted(names) and
             summaries == [('FAILED' if failed else 'ok', str(passed), str(failed))] and
             returncode == (101 if failed else 0))
 return {name: ('PASS' if value == 'ok' else 'FAIL') for name, value in found} if complete else {}


def report_markdown(report):
 lines = ['# MathGraph Check · Nyx', '', f"Profile: `{PROFILE}` · revision `{report['requested_revision']}`", '',
          f"**{report['status']}** · finite native obligations. Mission adequacy remains UNKNOWN.", '',
          '| Obligation | Result | Evidence / next action |', '|---|---|---|']
 for cid, row in report['evidence_profile']['claims'].items():
  ref = row.get('reference') or report['inventory']['claims'][cid].get('next_check', 'Run the supported native check; inspect apparatus diagnostics.')
  lines.append('| '+cid+' | '+row['status']+' | '+ref.replace('|','\\|')+' |')
 counts = report['evidence_profile']['proposed_inventory']
 lines += ['', f"Proposed inventory: {counts['supported']} supported, {counts['failed']} failed, {counts['unknown']} unknown of {counts['total']}.",
           'Owner-confirmed inventory: no review supplied; N=0 and percentages are undefined.', '',
           'All rows remain visible, including unexecuted, failed and owner-dependent obligations. Passing finite cases do not establish completeness or mission safety.', '',
           'The collector measures source identity and raw execution. Importing this report requires trust in that collector; a digest alone does not authenticate execution.']
 lines += ['', '## Diagnostic facets — separate from the 24-obligation inventory', '', '| Diagnostic | Result | Parent obligation |', '|---|---|---|']
 for name,row in report.get('diagnostic_facets',{}).items():
  lines.append('| '+name+' | '+row['status']+' | '+row['parent_obligation']+' |')
 lines += ['', 'A diagnostic PASS does not satisfy its mission obligation; a diagnostic FAIL is a bounded counterexample to that diagnostic expectation.', '', '## Mission-owner inputs still required']
 for cid,question in OWNER_INPUTS.items(): lines += ['', '**'+cid+'**: '+question]
 precision=report.get('precision_profile',{})
 if precision:
  a=precision['assessment'];m=precision['observation']
  lines += ['', '## Versioned precision profile', '', 'Measured maximum absolute epoch error (ns): '+str(m.get('max_abs_error_ns','UNKNOWN')), 'Proposed budget assessment: '+a['proposed_status']+'; owner admission: '+a['owner_status']+'; warrant: '+a['warrant']+'.', 'Reason: '+a['reason'], 'Missing profile fields: '+', '.join(a['missing']), 'Authority is limited to the user-delegated MathGraph development profile. No flight-mission obligation is promoted.']
 if report.get('reason'): lines += ['', 'Reason: '+report['reason']]
 return '\n'.join(lines)+'\n'


def collect(root, out, revision, *, timeout=1500):
 root, out = root.resolve(), out.resolve()
 if out.is_relative_to(root): raise ValueError('keep generated evidence outside the disposable subject checkout')
 out.mkdir(parents=True, exist_ok=False)
 contract = inventory()
 raw = (json.dumps(contract, sort_keys=True, indent=2)+'\n').encode()
 (out/'inventory.json').write_bytes(raw)
 observations = {'revision': revision, 'contract_sha256': digest(raw), 'claims': {}}
 precision_native={}
 report = {'schema': 'mathgraph.nyx-check.v1', 'profile': PROFILE, 'repository': 'metalogiclabs/nyx',
           'requested_revision': revision, 'inventory': contract, 'execution': [], 'source': {}}
 try:
  if not re.fullmatch('[0-9a-f]{40}', revision): raise ValueError('a complete source revision is required')
  if native.git(root, 'rev-parse', 'HEAD') != revision or native.git(root, 'status', '--porcelain'):
   raise ValueError('use a clean disposable checkout at the requested revision')
  remote = native.git(root, 'remote', 'get-url', 'origin')
  if remote.removesuffix('.git') not in ('https://github.com/metalogiclabs/nyx','git@github.com:metalogiclabs/nyx'):
   raise ValueError('repository not enabled by this profile')
  changed = native.git(root, 'diff', '--name-only', native.FIXED, revision).splitlines()
  retained = validate_source_scope(changed, lambda p: subprocess.check_output(['git','-C',str(root),'show',revision+':'+p]))
  candidate = subprocess.check_output(['git','-C',str(root),'show',revision+':'+native.EXPORTER])
  report['source'] = {'subject_revision': revision, 'baseline': native.FIXED, 'changed_paths': changed,
                      'exporter_sha256': digest(candidate), 'retained_test_fixtures_sha256': retained}
  subprocess.run(['git','-C',str(root),'checkout','--detach',native.FIXED], check=True, capture_output=True)
  native.instrument(root, out)
  (root/native.EXPORTER).write_bytes(candidate)
  destination=root/'.mathgraph/native'; destination.mkdir()
  for panel in (*PANELS, 'owner_facets'):
   target=root/'.mathgraph/export_contract.rs' if panel == 'export_contract' else destination/(panel+'.rs')
   target.write_bytes(ASSETS.joinpath(panel+'.rs').read_bytes())
  manifest='''[package]
name = "mathgraph-nyx-check"
version = "0.1.0"
edition = "2024"
license = "AGPL-3.0-or-later"
[workspace]
[dependencies]
nyx-space = { path = "../../nyx-core", default-features = false }
anise = { version = "0.10.6", features = ["analysis"] }
arrow = { version = "59.0.0", default-features = false }
parquet = { version = "59.0.0", default-features = false, features = ["arrow", "zstd"] }
rstest = "0.26.1"
[profile.dev]
debug = 0
incremental = false
[profile.test]
debug = 0
incremental = false
'''
  for panel in (*PANELS, 'owner_facets'):
   path = '../export_contract.rs' if panel=='export_contract' else panel+'.rs'
   manifest += f'\n[[test]]\nname = "{panel}"\npath = "{path}"\n'
  (destination/'Cargo.toml').write_text(manifest)
  subprocess.run(['cargo','generate-lockfile','--manifest-path',str(destination/'Cargo.toml')], check=True, capture_output=True,timeout=180)
  shutil.copyfile(destination/'Cargo.lock',out/'native-Cargo.lock')
  report['source'].update(consumer_commit=native.commit(root,'Run existing finite Nyx probes through MathGraph Check'),
      lock_sha256=digest((destination/'Cargo.lock').read_bytes()),
      probes_sha256={p:digest(ASSETS.joinpath(p+'.rs').read_bytes()) for p in (*PANELS, 'owner_facets')})
  (out/'native').mkdir()
  for panel, names in {**PANELS, "owner_facets": {n:n for n in FACETS}}.items():
   command=['cargo','test','--locked','--manifest-path',str(destination/'Cargo.toml'),'--test',panel,'--','--test-threads=1','--show-output' if panel == 'owner_facets' else '--nocapture']
   try:
    completed=subprocess.run(command,cwd=out,capture_output=True,text=True,timeout=timeout)
    execution={'panel':panel,'command':command,'returncode':completed.returncode,'stdout':completed.stdout,'stderr':completed.stderr}
    results=classify(completed.returncode,completed.stdout,names.values())
   except (OSError,subprocess.SubprocessError) as error:
    execution={'panel':panel,'command':command,'error':str(error)};results={}
   reference=f'native/{panel}.json'
   (out/reference).write_text(json.dumps(execution,indent=2)+'\n')
   report['execution'].append({'panel':panel,'complete':bool(results),'reference':reference})
   if panel == 'owner_facets':
    precision_native=execution
    report['diagnostic_facets']=diagnostics(execution,classify)
    continue
   for cid, name in names.items():
    observations['claims'][cid]={'status':results.get(name,'UNKNOWN'),'method':'native Rust selected-test replay',
       'scope':'Frozen finite consumer on recorded nonpremium instrumented source; author-proposed expectation', 'reference':reference}
  if native.git(root,'status','--porcelain'): raise ValueError('source changed during native collection')
  native.git(root,'bundle','create',str(out/'consumer.bundle'),'HEAD','^'+native.FIXED)
 except (OSError,ValueError,AssertionError,subprocess.SubprocessError) as error:
  report['reason']=str(error)[:600]
  # Invalid/incomplete collection cannot retain earlier apparently conclusive results.
  observations['claims']={}
  report['diagnostic_facets']=diagnostics({},classify)
  precision_native={}
 report['evidence_profile']=profile(raw,observations,revision=revision)
 statuses=[r['status'] for r in report['evidence_profile']['claims'].values()]
 report['precision_profile']=precision_projection(precision_native,revision)
 report['owner_inputs']=dict(OWNER_INPUTS)
 statuses += [row['status'] for row in report['diagnostic_facets'].values()]
 report['status']=verdict(statuses)
 (out/'observation.json').write_text(json.dumps(observations,indent=2)+'\n')
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 md=report_markdown(report);(out/'report.md').write_text(md)
 table=''.join('<tr><td>'+html.escape(cid)+'</td><td>'+row['status']+'</td><td>'+html.escape(row['expectation'])+'</td></tr>' for cid,row in report['evidence_profile']['claims'].items())
 (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>MathGraph Check · Nyx</title><style>body{font:16px/1.5 system-ui;max-width:1100px;margin:2em auto;padding:1em}table{border-collapse:collapse;width:100%}td,th{padding:.6em;text-align:left;border-bottom:1px solid #ccc}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>MathGraph Check · Nyx</h1><p>'+html.escape(report['status'])+' · finite observations; mission adequacy UNKNOWN</p><table><thead><tr><th>Obligation</th><th>Result</th><th>Expectation</th></tr></thead><tbody>'+table+'</tbody></table><details><summary>Evidence and boundary</summary><pre>'+html.escape(md)+'</pre></details>')
 return report


def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--revision',required=True);p.add_argument('--out',type=Path,required=True)
 args=p.parse_args(argv)
 try:
  report=collect(args.root,args.out,args.revision); print(json.dumps({'status':report['status'],'report':str(args.out/'report.html')}))
  return {'PASS':0,'FAIL':1,'UNKNOWN':2}[report['status']]
 except (OSError,ValueError) as e:
  print(json.dumps({'status':'UNKNOWN','reason':str(e)}));return 2

if __name__=='__main__': raise SystemExit(main())
