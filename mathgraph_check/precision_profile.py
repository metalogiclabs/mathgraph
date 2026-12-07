"""Assess finite timestamp evidence against an explicitly versioned profile.

A configured semantic verifier must independently admit owner approval. Data
labels, reviewer strings, hashes and a passing measurement cannot provide it.
"""
from __future__ import annotations
import argparse
import hashlib
from importlib.resources import files
import json
from pathlib import Path
import re
import sys

from .casebook import parse
from mathgraph.semantic_validation import (InformalClaim, FormalClaim,
    SemanticValidationEvidence, SemanticValidationReceipt, semantic_subject_hash, validate_claim_translation)
from mathgraph.hashing import sha256_hex

SCHEMA = 'mathgraph.nyx-precision-profile.v1'
METHOD = 'nyx.utc-parquet-epoch-roundtrip.16-cases.v1'
CASE_IDS = [f'utc-{ns}-{row}' for ns in (0,1,789,999,1000,1001,123456789,999999999) for row in (0,1)]
REQUIRED = ('profile_id','version','mission','consumer','mission_phase','purpose','operating_scope',
            'clock_policy','requirement_reference','consequence','owner','approval_reference')


def profile_digest(profile):
    return hashlib.sha256(json.dumps(profile,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def draft():
    return parse(files('mathgraph_check').joinpath('data/nyx/precision-profile-draft.json').read_bytes())


def measurements(native, revision):
    """Read all exact native samples; never infer zero error from test success."""
    result={'schema':'mathgraph.nyx-precision-observation.v1','method':METHOD,
            'revision':revision,'input_time_scale':'UTC','serialization_time_scale':'UTC',
            'unit':'ns','case_ids':list(CASE_IDS),'samples':[],
            'status':'UNKNOWN','reference':'native/owner_facets.json'}
    # Use the existing strict named-test classifier, including determinate
    # assertion failures. A real over-budget observation is not an apparatus error.
    from .nyx_check import classify
    from .nyx_obligations import FACETS
    verdicts=classify(native.get('returncode'),native.get('stdout',''),FACETS)
    if native.get('panel') != 'owner_facets' or not verdicts:
        result['reason']='Native execution is incomplete or indeterminate';return result
    matches=re.findall(r'^PRECISION_SAMPLE\t([^\t\n]+)\t(-?\d+)\t(-?\d+)\tns$',native.get('stdout',''),re.M)
    if sorted(x[0] for x in matches) != sorted(CASE_IDS):
        result['reason']='Exact measured case roster missing or duplicated';return result
    for name,expected,observed in matches:
        result['samples'].append({'id':name,'reference_tai_ns':expected,'observed_tai_ns':observed,
                                  'error_ns':str(int(observed)-int(expected))})
    result['max_abs_error_ns']=str(max(abs(int(x['error_ns'])) for x in result['samples']))
    if (verdicts['epoch_residuals_for_eight_fractions']=='PASS') != (result['max_abs_error_ns']=='0'):
        result['reason']='Native exact-fidelity verdict contradicts measured error';return result
    result['status']='MEASURED'
    return result


def assess(profile, evidence, *, revision, owner_verifier=None):
    """The verifier is trusted host configuration, never loaded from profile data.

    This returns a separate, finite profile assessment. It does not change the
    original inventory or adopt/discharge a mission requirement automatically.
    """
    if not isinstance(profile,dict): raise ValueError('profile must be an object')
    if not isinstance(evidence,dict): raise ValueError('evidence must be an object')
    output={'schema':'mathgraph.nyx-precision-assessment.v1','profile_sha256':profile_digest(profile),
            'requested_revision':revision,'proposed_status':'UNKNOWN','owner_status':'UNKNOWN',
            'warrant':'UNKNOWN','reason':'','missing':[],
            'boundary':'Finite evidence and exact profile scope only. Owner admission requires a configured trusted verifier. Native producer authenticity is an external trust boundary. No inventory promotion or mission-safety conclusion.'}
    if profile.get('schema') != SCHEMA:
        output['reason']='UNSUPPORTED_PROFILE';return output
    missing=[k for k in REQUIRED if not isinstance(profile.get(k),str) or not profile[k].strip()]
    if profile.get('max_abs_epoch_error_ns') is None: missing.append('max_abs_epoch_error_ns')
    output['missing']=missing
    if missing:
        output['reason']='OWNER_PROFILE_INPUTS_MISSING';return output
    if (type(profile.get('max_abs_epoch_error_ns')) is not int or profile['max_abs_epoch_error_ns']<0
            or profile.get('unit')!='ns'):
        output['reason']='EXPLICIT_INTEGER_NANOSECOND_BUDGET_REQUIRED';return output
    if (profile.get('method')!=METHOD or profile.get('case_ids')!=CASE_IDS
            or profile.get('input_time_scale')!='UTC' or profile.get('serialization_time_scale')!='UTC'):
        output['reason']='UNSUPPORTED_OPERATING_DOMAIN';return output
    if (not re.fullmatch('[a-f0-9]{40}',revision) or evidence.get('revision')!=revision
            or evidence.get('status')!='MEASURED' or evidence.get('method')!=METHOD
            or evidence.get('unit')!='ns' or evidence.get('input_time_scale')!='UTC'
            or evidence.get('serialization_time_scale')!='UTC' or evidence.get('case_ids')!=CASE_IDS):
        output['reason']='EVIDENCE_NOT_APPLICABLE';return output
    samples=evidence.get('samples',[])
    try:
        if sorted(x['id'] for x in samples)!=sorted(CASE_IDS): raise ValueError('case roster')
        errors=[]
        for row in samples:
            if any(not isinstance(row.get(k),str) or not re.fullmatch(r'-?\d+',row[k])
                   for k in ('reference_tai_ns','observed_tai_ns','error_ns')): raise ValueError('integer samples')
            error=int(row['observed_tai_ns'])-int(row['reference_tai_ns'])
            if error!=int(row['error_ns']): raise ValueError('inconsistent sample')
            errors.append(abs(error))
        maximum=max(errors)
        if str(maximum)!=evidence.get('max_abs_error_ns'): raise ValueError('maximum mismatch')
    except (TypeError,KeyError,ValueError):
        output['reason']='MEASUREMENT_INCOMPLETE_OR_INCONSISTENT';return output
    output['measured_max_abs_error_ns']=str(maximum)
    output['budget_ns']=str(profile['max_abs_epoch_error_ns'])
    output['proposed_status']='PASS' if maximum<=profile['max_abs_epoch_error_ns'] else 'FAIL'
    informal=InformalClaim(profile['profile_id'],profile['purpose'],source_ref=profile['requirement_reference'],
                           metadata={'profile_sha256':output['profile_sha256'],'owner':profile['owner'],
                                     'approval_reference':profile['approval_reference']})
    formal=FormalClaim(profile['profile_id']+':budget',
                      'max(abs(observed_TAI_ns-reference_TAI_ns)) <= '+str(profile['max_abs_epoch_error_ns']),
                      formal_system=METHOD,metadata={'profile':profile})
    approval=SemanticValidationEvidence('owner:'+profile['profile_id'],'human_review',
        reviewer=profile['owner'],metadata={'profile_sha256':output['profile_sha256'],
                                           'approval_reference':profile['approval_reference']})
    admitted=validate_claim_translation(informal,formal,evidence=(approval,),verifier=owner_verifier)
    output['owner_status']=admitted.status.value if admitted.ok else 'UNKNOWN'
    output['admission']=admitted.to_dict()
    if admitted.ok:
        output['warrant']='WARRANTED_BOUNDED' if output['proposed_status']=='PASS' else 'REJECTED_BOUNDED'
        output['reason']='FINITE_PROFILE_COMPARISON_AND_OWNER_ADMISSION_COMPLETE'
    else: output['reason']='OWNER_APPROVAL_NOT_ADMITTED'
    return output


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile',type=Path,required=True);p.add_argument('--native',type=Path,required=True)
    p.add_argument('--revision',required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(argv)
    result=assess(parse(args.profile.read_bytes()),measurements(parse(args.native.read_bytes()),args.revision),revision=args.revision)
    with args.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'proposed_status':result['proposed_status'],'owner_status':result['owner_status'],'warrant':result['warrant']}))
    return 2 if result['warrant']=='UNKNOWN' else 0

def development_profile():
    return parse(files('mathgraph_check').joinpath('data/nyx/precision-profile-development.json').read_bytes())


def development_owner_verifier(informal, formal, evidence, assumptions):
    """Trusted controller policy for this delegated DEVELOPMENT profile only.

    This is not an external owner's identity verifier. Only the exact packaged
    controller-owned profile is admitted. The live publisher invokes it after
    reclassifying evidence in its separate trusted, default-branch job.
    """
    approved=development_profile()
    accepted=(informal.get('metadata',{}).get('profile_sha256')==profile_digest(approved)
              and formal.get('metadata',{}).get('profile')==approved
              and evidence.metadata.get('approval_reference')==approved['approval_reference'])
    return SemanticValidationReceipt(evidence.evidence_id,sha256_hex(evidence.to_dict()),
        semantic_subject_hash(informal,formal,assumptions),'mathgraph.delegated-development-profile.v1',
        'Exact reviewed controller policy under user delegation','MathGraph development only; 16 frozen UTC instants',
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        hashlib.sha256(sys.version.encode()).hexdigest(),
        'SUPPORTED' if accepted else 'UNKNOWN',('docs/nyx-precision-profile.md#development-acceptance-profile',))


def projection(native, revision, *, admit_development=False):
    observed=measurements(native,revision)
    selected=development_profile()
    return {'profile':selected,'observation':observed,'assessment':assess(selected,observed,revision=revision,
              owner_verifier=development_owner_verifier if admit_development else None)}


if __name__=='__main__':raise SystemExit(main())
