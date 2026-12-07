"""Owner admission is a controlled test fixture, never a real mission approval."""
from copy import deepcopy
import pytest
from mathgraph.hashing import sha256_hex
from mathgraph.semantic_validation import SemanticValidationReceipt, semantic_subject_hash
from mathgraph_check.precision_profile import (draft, measurements, assess, CASE_IDS, METHOD, profile_digest)

REV='a'*40

def proposed():
 p=draft()
 for key in ('mission','consumer','mission_phase','purpose','operating_scope','clock_policy','requirement_reference','consequence','owner','approval_reference'):
  p[key]='TEST_ONLY:'+key
 p['max_abs_epoch_error_ns']=10
 return p


def native(error=0):
 from mathgraph_check.nyx_obligations import FACETS
 stdout=''.join('test '+n+' ... '+('FAILED' if error and n=='epoch_residuals_for_eight_fractions' else 'ok')+'\n' for n in FACETS)
 stdout+=''.join(f'PRECISION_SAMPLE\t{cid}\t1000000000000000000\t{1000000000000000000+error}\tns\n' for cid in CASE_IDS)
 stdout+=f'test result: {"FAILED" if error else "ok"}. {4 if error else 5} passed; {1 if error else 0} failed;\n'
 return {'panel':'owner_facets','returncode':101 if error else 0,'stdout':stdout}


def verifier(approved):
 expected=profile_digest(approved)
 def configured(informal,formal,evidence,assumptions):
  # This explicitly trusted test callback stands for independently authenticated
  # owner review; it is never enabled by a profile field or CLI argument.
  match=informal['metadata']['profile_sha256']==expected
  return SemanticValidationReceipt(evidence.evidence_id,sha256_hex(evidence.to_dict()),
   semantic_subject_hash(informal,formal,assumptions),'TEST_ONLY:configured-owner',
   'TEST_ONLY:exact-profile-review','TEST_ONLY:finite-cases','b'*64,'c'*64,
   'SUPPORTED' if match else 'UNKNOWN',('TEST_ONLY:approval',))
 return configured


@pytest.mark.parametrize('error,expected',[(0,'PASS'),(10,'PASS'),(11,'FAIL'),(-11,'FAIL')])
def test_budget_boundary_is_integer_exact(error,expected):
 p=proposed();r=assess(p,measurements(native(error),REV),revision=REV,owner_verifier=verifier(p))
 assert r['proposed_status']==expected
 assert r['warrant']==('WARRANTED_BOUNDED' if expected=='PASS' else 'REJECTED_BOUNDED')


def test_approval_labels_and_hashes_never_authorize():
 p=proposed();p['approved']=True;p['approval_sha256']='d'*64
 r=assess(p,measurements(native(),REV),revision=REV)
 assert r['proposed_status']=='PASS' and r['owner_status']=='UNKNOWN' and r['warrant']=='UNKNOWN'


def test_missing_inputs_are_explicit_and_never_defaulted():
 r=assess(draft(),measurements(native(),REV),revision=REV)
 assert r['proposed_status']=='UNKNOWN' and 'mission' in r['missing'] and 'clock_policy' in r['missing']
 assert r['warrant']=='UNKNOWN'


@pytest.mark.parametrize('key,value',[('unit','us'),('max_abs_epoch_error_ns',True),('max_abs_epoch_error_ns',-1),('input_time_scale','TAI')])
def test_wrong_units_and_unsupported_domain_abstain(key,value):
 p=proposed();p[key]=value
 r=assess(p,measurements(native(),REV),revision=REV,owner_verifier=verifier(p))
 assert r['proposed_status']=='UNKNOWN' and r['warrant']=='UNKNOWN'


def test_stale_revision_duplicate_missing_and_inconsistent_measurements_abstain():
 p=proposed();e=measurements(native(),REV)
 variants=[]
 for key,value in [('revision','b'*40),('unit','us'),('max_abs_error_ns','1')]:
  x=deepcopy(e);x[key]=value;variants.append(x)
 x=deepcopy(e);x['samples'].pop();variants.append(x)
 x=deepcopy(e);x['samples'][0]['error_ns']='1';variants.append(x)
 for x in variants:assert assess(p,x,revision=REV,owner_verifier=verifier(p))['warrant']=='UNKNOWN'
 assert measurements({'panel':'owner_facets','returncode':0,'stdout':native()['stdout']+native()['stdout']},REV)['status']=='UNKNOWN'


def test_changed_budget_or_scope_needs_new_admission():
 old=proposed();p=deepcopy(old);p['max_abs_epoch_error_ns']=20
 r=assess(p,measurements(native(),REV),revision=REV,owner_verifier=verifier(old))
 assert r['proposed_status']=='PASS' and r['warrant']=='UNKNOWN'
 p=deepcopy(old);p['operating_scope']='TEST_ONLY:changed'
 assert assess(p,measurements(native(),REV),revision=REV,owner_verifier=verifier(old))['warrant']=='UNKNOWN'


def test_delegated_development_authority_is_separate_from_producer():
 from mathgraph_check.precision_profile import projection,development_profile,development_owner_verifier
 r=projection(native(),REV)
 assert r['assessment']['proposed_status']=='PASS' and r['assessment']['warrant']=='UNKNOWN'
 r=projection(native(),REV,admit_development=True)
 assert r['assessment']['warrant']=='WARRANTED_BOUNDED'
 assert 'no flight mission' in r['profile']['mission']
 p=development_profile();p['max_abs_epoch_error_ns']=1
 assert assess(p,measurements(native(),REV),revision=REV,owner_verifier=development_owner_verifier)['warrant']=='UNKNOWN'
