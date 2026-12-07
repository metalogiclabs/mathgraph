import json
from pathlib import Path
import subprocess
import sys
import pytest
from mathgraph_check import nyx_check as check
from mathgraph_check.claim_profile import profile


def test_incomplete_or_inconsistent_native_output_never_passes():
 good='test a ... ok\ntest b ... FAILED\ntest result: FAILED. 1 passed; 1 failed; 0 ignored;\n'
 assert check.classify(101,good,['a','b'])=={'a':'PASS','b':'FAIL'}
 for code,text in [(0,good),(101,good.replace('1 failed','0 failed')),(101,good.replace('test a ... ok\n','')),(101,good+'test b ... FAILED\n')]:
  assert check.classify(code,text,['a','b'])=={}


def test_unchecked_obligations_remain_visible_alongside_finite_passes():
 contract=check.inventory(); raw=json.dumps(contract).encode(); revision='a'*40
 claims={cid:{'status':'PASS','method':'native','scope':'finite','reference':'raw.json'}
         for names in check.PANELS.values() for cid in names}
 result=profile(raw,{'revision':revision,'contract_sha256':check.digest(raw),'claims':claims},revision=revision)
 assert result['proposed_inventory']['total']==24
 assert result['proposed_inventory']['supported']==19
 assert result['proposed_inventory']['unknown']==5
 assert result['recorded_confirmed_inventory']['total']==0
 report={'requested_revision':revision,'status':'UNKNOWN','inventory':contract,'evidence_profile':result}
 text=check.report_markdown(report)
 for cid in check.UNASSESSED: assert cid in text and result['claims'][cid]['status']=='UNKNOWN'
 assert 'mission-precision-budget' in text


def test_packaged_probes_match_existing_qualified_sources():
 root=Path(__file__).parents[1]
 for original,asset in [('examples/nyx_export_contract.rs','export_contract.rs'),('audits/nyx104/roundtrip.rs','roundtrip.rs'),('audits/nyx104/epoch_fidelity.rs','epoch_fidelity.rs')]:
  assert (root/original).read_bytes()==check.ASSETS.joinpath(asset).read_bytes()


def test_installed_cli_dispatches_profile_help():
 r=subprocess.run([sys.executable,'-m','mathgraph_check.codex_hook','check-nyx','--help'],capture_output=True,text=True)
 assert r.returncode==0 and '--revision' in r.stdout


def test_unsupported_source_never_runs_native(monkeypatch,tmp_path):
 root=tmp_path/'subject';root.mkdir(); revision='a'*40
 def git(_root,*args):
  return {('rev-parse','HEAD'):revision,('status','--porcelain'):'',('remote','get-url','origin'):'https://github.com/another/repo.git'}[args]
 monkeypatch.setattr(check.native,'git',git)
 result=check.collect(root,tmp_path/'report',revision)
 assert result['status']=='UNKNOWN'
 assert result['evidence_profile']['proposed_inventory']['unknown']==24
 assert not result['execution']


def test_unqualified_dependency_change_is_unknown(monkeypatch,tmp_path):
 root=tmp_path/'subject';root.mkdir(); revision='a'*40
 def git(_root,*args):
  return {('rev-parse','HEAD'):revision,('status','--porcelain'):'',('remote','get-url','origin'):'https://github.com/metalogiclabs/nyx.git',('diff','--name-only',check.native.FIXED,revision):'nyx-core/Cargo.toml'}[args]
 monkeypatch.setattr(check.native,'git',git)
 result=check.collect(root,tmp_path/'report',revision)
 assert result['status']=='UNKNOWN' and 'unsupported changed dependency' in result['reason']


def recorded_report(tmp_path):
 from mathgraph_check import publish_nyx_check
 revision='a'*40;contract=check.inventory();raw=(json.dumps(contract,sort_keys=True,indent=2)+'\n').encode()
 (tmp_path/'inventory.json').write_bytes(raw);(tmp_path/'native').mkdir()
 observation={'revision':revision,'contract_sha256':check.digest(raw),'claims':{}}
 for panel,names in check.PANELS.items():
  stdout=''.join('test '+name+' ... ok\n' for name in names.values())+f'test result: ok. {len(names)} passed; 0 failed; 0 ignored;\n'
  (tmp_path/'native'/f'{panel}.json').write_text(json.dumps({'panel':panel,'returncode':0,'stdout':stdout}))
  for cid in names: observation['claims'][cid]={'status':'PASS','method':'native Rust selected-test replay','scope':'Frozen finite consumer on recorded nonpremium instrumented source; author-proposed expectation','reference':f'native/{panel}.json'}
 report={'repository':'metalogiclabs/nyx','profile':check.PROFILE,'requested_revision':revision,'inventory':contract,
         'evidence_profile':profile(raw,observation,revision=revision),'status':'UNKNOWN'}
 from mathgraph_check.nyx_obligations import FACETS,OWNER_INPUTS,diagnostics
 extra={'returncode':0,'stdout':''.join('test '+n+' ... ok\n' for n in FACETS)+f'test result: ok. {len(FACETS)} passed; 0 failed; 0 ignored;\n'}
 (tmp_path/'native/owner_facets.json').write_text(json.dumps(extra))
 report['diagnostic_facets']=diagnostics(extra,check.classify);report['owner_inputs']=dict(OWNER_INPUTS)
 from mathgraph_check.precision_profile import projection
 report['precision_profile']=projection(extra,revision)
 (tmp_path/'report.json').write_text(json.dumps(report))
 return publish_nyx_check,report,revision


def test_publisher_recomputes_counts_and_refuses_tampered_evidence(tmp_path):
 publisher,report,revision=recorded_report(tmp_path)
 assert publisher.validate(tmp_path,revision)['status']=='UNKNOWN'
 report['status']='PASS';(tmp_path/'report.json').write_text(json.dumps(report))
 with pytest.raises(ValueError,match='verdict'): publisher.validate(tmp_path,revision)
 report['status']='UNKNOWN';(tmp_path/'report.json').write_text(json.dumps(report))
 path=tmp_path/'native/export_contract.json';native=json.loads(path.read_text());native['stdout']='compiler failed';path.write_text(json.dumps(native))
 with pytest.raises(ValueError,match='projection'): publisher.validate(tmp_path,revision)


def test_publisher_refuses_wrong_revision_and_inventory(tmp_path):
 publisher,report,revision=recorded_report(tmp_path)
 with pytest.raises(ValueError,match='subject'): publisher.validate(tmp_path,'b'*40)
 report['inventory']['claims'].pop('mission-precision-budget');(tmp_path/'report.json').write_text(json.dumps(report))
 with pytest.raises(ValueError,match='inventory'): publisher.validate(tmp_path,revision)


def test_precision_pr_fixture_must_equal_the_independent_probe():
 path='nyx-core/tests/parquet_epoch_fidelity.rs'
 raw=check.ASSETS.joinpath('epoch_fidelity.rs').read_bytes()
 assert check.validate_source_scope([check.native.EXPORTER,path],lambda p:raw)=={path:check.digest(raw)}
 for changed,content in [([path],raw+b'\n'),(['nyx-core/Cargo.toml'],raw),(['nyx-core/tests/another.rs'],raw)]:
  with pytest.raises(ValueError,match='unsupported changed dependency'):
   check.validate_source_scope(changed,lambda p:content)


def test_check_readback_retries_reads_without_repeating_publication(monkeypatch):
 from mathgraph_check import publish_nyx_check as publisher
 calls=[]
 def api(endpoint):
  calls.append(endpoint)
  if len(calls)<3: raise subprocess.CalledProcessError(1,['gh','api',endpoint])
  return {'id':42}
 monkeypatch.setattr(publisher,'api',api)
 monkeypatch.setattr(publisher.time,'sleep',lambda seconds:None)
 assert publisher.readback_check('repos/metalogiclabs/nyx/check-runs/42')=={'id':42}
 assert len(calls)==3
 monkeypatch.setattr(publisher,'api',lambda endpoint:(_ for _ in ()).throw(subprocess.CalledProcessError(1,['gh','api',endpoint])))
 with pytest.raises(subprocess.CalledProcessError):publisher.readback_check('same-read')
