"""Known, deliberately reverted precision fault; not an unseen-change benchmark."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mathgraph_check import nyx_native as subject
from mathgraph_check.precision_profile import development_profile, measurements, assess


def run(root,out):
 root=root.resolve();out=out.resolve()
 if out.is_relative_to(root):raise ValueError('keep evidence outside subject')
 out.mkdir(parents=True,exist_ok=False)
 if subject.git(root,'status','--porcelain'):raise ValueError('expected clean instrumented checkout')
 exporter=root/subject.EXPORTER;original=exporter.read_text()
 fixed='Formatter::new(s.epoch().to_time_scale(TimeScale::UTC), ISO8601_STD).to_string()'
 if original.count(fixed)!=2:raise ValueError('both precision repair sites must match exactly')
 # Only ordinary export is deliberately reverted. The fixture and budget stay fixed.
 broken=original.replace(fixed,'s.epoch().to_time_scale(TimeScale::UTC).to_isoformat()',1)
 profile=development_profile();revisions=[];results={}
 try:
  for name,source in [('original',original),('known-truncation-regression',broken),('restored',original)]:
   exporter.write_text(source)
   rev=subject.git(root,'rev-parse','HEAD') if name=='original' else subject.commit(root,'Precision profile native control: '+name)
   revisions.append(rev)
   command=['cargo','test','--locked','--manifest-path',str(root/'.mathgraph/native/Cargo.toml'),
            '--test','owner_facets','--','--test-threads=1','--show-output']
   p=subprocess.run(command,cwd=out,text=True,capture_output=True,timeout=900)
   native={'panel':'owner_facets','source':rev,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
   (out/(name+'-native.json')).write_text(json.dumps(native,indent=2)+'\n')
   observed=measurements(native,rev);r=assess(profile,observed,revision=rev)
   results[name]={'source':rev,'exporter_sha256':hashlib.sha256(exporter.read_bytes()).hexdigest(),
                  'observation':observed,'assessment':r}
   (out/'result.json').write_text(json.dumps(results,indent=2)+'\n')
   if subject.git(root,'status','--porcelain'):raise ValueError('source changed during collection')
   print(json.dumps({'stage':name,'proposed_status':r['proposed_status'],'owner_status':r['owner_status']}),flush=True)
  assert results['original']['assessment']['proposed_status']=='PASS'
  assert results['known-truncation-regression']['assessment']['proposed_status']=='FAIL'
  assert int(results['known-truncation-regression']['observation']['max_abs_error_ns'])>0
  assert results['restored']['assessment']['proposed_status']=='PASS'
  assert all(r['assessment']['warrant']=='UNKNOWN' for r in results.values())
  assert exporter.read_text()==original
  subject.git(root,'bundle','create',str(out/'consumer.bundle'),'HEAD','^'+subject.FIXED)
 finally:
  if exporter.read_text()!=original:
   exporter.write_text(original)
   subject.commit(root,'Restore original exporter after incomplete precision control')
 return results

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();run(a.root,a.out)
