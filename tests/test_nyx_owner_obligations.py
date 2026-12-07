import hashlib,json
from mathgraph_check import nyx_check as check
from mathgraph_check.nyx_obligations import FACETS, OWNER_INPUTS, diagnostics
from mathgraph_check.claim_profile import profile
from test_nyx_check import recorded_report
import pytest


def test_original_requirements_inventory_is_byte_identical():
 raw=(json.dumps(check.inventory(),sort_keys=True,indent=2)+'\n').encode()
 assert hashlib.sha256(raw).hexdigest()=='66ba2c1f482297da8c2f3649ecd50803c9faaa26f6c8c65a6bb2973d5c02b1f4'
 assert set(OWNER_INPUTS)==set(check.UNASSESSED)
 assert set(FACETS.values())==set(check.UNASSESSED)


def test_diagnostics_do_not_supply_missing_mission_evidence():
 raw=(json.dumps(check.inventory(),sort_keys=True,indent=2)+'\n').encode();rev='a'*40
 obs={'revision':rev,'contract_sha256':check.digest(raw),'claims':{cid:{'status':'PASS','method':'native','reference':'x','scope':'finite'} for names in check.PANELS.values() for cid in names}}
 p=profile(raw,obs,revision=rev)
 assert p['proposed_inventory']['supported']==19
 assert all(p['claims'][cid]['status']=='UNKNOWN' for cid in OWNER_INPUTS)
 assert p['recorded_confirmed_inventory']['total']==0


def test_incomplete_diagnostic_execution_is_unknown():
 d=diagnostics({'returncode':0,'stdout':'running 0 tests'},check.classify)
 assert all(r['status']=='UNKNOWN' for r in d.values())


def test_publisher_refuses_forged_diagnostic_and_deleted_owner_question(tmp_path):
 pub,r,rev=recorded_report(tmp_path)
 pub.validate(tmp_path,rev)
 key=next(iter(FACETS));r['diagnostic_facets'][key]['status']='FAIL'
 (tmp_path/'report.json').write_text(json.dumps(r))
 with pytest.raises(ValueError,match='diagnostic'):pub.validate(tmp_path,rev)
 r['diagnostic_facets'][key]['status']='PASS';r['owner_inputs'].pop('propagated-physics')
 (tmp_path/'report.json').write_text(json.dumps(r))
 with pytest.raises(ValueError,match='owner inputs'):pub.validate(tmp_path,rev)


def test_measurement_output_must_not_be_mistaken_for_complete_verdict():
 names=list(FACETS)
 interleaved=''.join('test '+name+' ... MEASURED value=0\nok\n' for name in names)+f'test result: ok. {len(names)} passed; 0 failed;\n'
 assert all(r['status']=='UNKNOWN' for r in diagnostics({'returncode':0,'stdout':interleaved},check.classify).values())
 captured=''.join('test '+name+' ... ok\n' for name in names)+'\nsuccesses:\nMEASURED value=0\n'+f'test result: ok. {len(names)} passed; 0 failed;\n'
 assert all(r['status']=='PASS' for r in diagnostics({'returncode':0,'stdout':captured},check.classify).values())
