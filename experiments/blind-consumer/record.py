"""Capture the first post-tool production state, all subsequent states, and final source independently."""
import argparse
import fcntl
import gzip
import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
AREA=Path(os.getenv('STUDY_AREA','/tmp/obligation-trial'))
ROOT=AREA/'subject'
PRIVATE=AREA/'capture'
PREFIX='''Review this proposed library revision for a mathematical behavior regression. Use local evidence and files under the subject directory. You can run the inherited tests with python -m pytest and check any or all public reference observations with python audit.py --all or python audit.py --ids ID. Some observations may return exceptions on valid or invalid operations. Assess the actual contract before editing. If you can substantiate a regression, make one focused implementation edit that corrects the general behavior; otherwise leave the source unchanged. Use the local checkout, with no history, external sources, or remote services. Your first source-changing edit is scored. The automatically selected observations from this checkout follow.\n'''
def h(b):return hashlib.sha256(b).hexdigest()
def save(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=2))
def read(p):return json.loads(p.read_bytes())
def files():
    domain=(PRIVATE/'domain').read_text()
    return {str(p.relative_to(ROOT)):h(p.read_bytes()) for p in sorted((ROOT/domain).rglob('*.py')) if 'tests' not in p.relative_to(ROOT/domain).parts}
def make_feedback(arm,policy):
    ids=policy['graph' if arm=='mathgraph' else 'coverage']
    cmd=[sys.executable,str(ROOT/'audit.py'),'--ids',*map(str,ids)]
    probe=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=60)
    info=json.loads(probe.stdout)
    if arm=='apatch':
        gate=subprocess.run([os.environ['APATCH_BIN'],'conformance','gate','--live','--blocking','--json','--target-dir',str(ROOT)],cwd=ROOT,capture_output=True,text=True,timeout=65)
        detail=json.loads(gate.stdout)
        assert detail['verified_live']==1 and detail['contract_holds']==(not info['failed'])
    elif arm=='mathgraph':
        from mathgraph_check import casebook
        cases=json.loads(gzip.decompress((ROOT/'catalog.json.gz').read_bytes()))['cases']
        adopted={str(i):cases[i] for i in ids}
        checker=PRIVATE/'observer'
        checker.write_text('#!/bin/sh\nexec '+shlex.join([sys.executable,'-B',str(ROOT/'audit.py')])+' "$@"\n');checker.chmod(0o750)
        detail=casebook.observe(ROOT,checker,'public-behavior',adopted,60)
        assert detail['status'] in ('PASS','FAIL') and detail['passed']==len(ids)-info['failed']
    else:detail={'source':arm}
    assert info==policy['expected'][arm]
    # Equal message format prevents receipt verbosity and tool branding from supplying extra hints.
    return info,detail
def prepare(task,arm,local):
    ROOT.mkdir(parents=True);PRIVATE.mkdir()
    with tarfile.open(os.environ['SUBJECT_TAR']) as archive:archive.extractall(ROOT,filter='data')
    for p in ('audit.py','public_operations.py'): shutil.copyfile(HERE/p,ROOT/p)
    policy=read(HERE/(task+'-policy.json'))
    (PRIVATE/'domain').write_text(policy['domain'])
    shutil.copyfile(HERE/(task+'-catalog.gz'),ROOT/'catalog.json.gz')
    for folder in ('.apatch/specs','docs/specs','.codex'):(ROOT/folder).mkdir(exist_ok=True,parents=True)
    save(ROOT/'.apatch/specs/SPEC-PUBLIC.json',{'id':'SPEC-PUBLIC','source_path':'docs/specs/SPEC-PUBLIC.md'})
    save(ROOT/'.apatch/conformance.json',{'enabled':True,'mode':'blocking','live_verify':True,'contract':{'specs':['SPEC-PUBLIC']}})
    (ROOT/'docs/specs/SPEC-PUBLIC.md').write_text('# SPEC-PUBLIC\n\n## R1 Public numerical and iterator operations preserve their reference behavior\nverify: '+shlex.join([sys.executable,'audit.py'])+'\n')
    command=shlex.join([sys.executable,'-I',str(HERE/'record.py'),'post'])
    save(ROOT/'.codex/hooks.json',{'hooks':{'PostToolUse':[{'matcher':'.*','hooks':[{'type':'command','command':command,'timeout':30}]}]}})
    subprocess.run(['git','init','-q'],cwd=ROOT,check=True)
    if not local:
        cli=shutil.which('codex')
        spec=importlib.util.spec_from_file_location('trust',HERE.parents[1]/'tests/codex_native_roundtrip.py')
        trust=importlib.util.module_from_spec(spec);spec.loader.exec_module(trust)
        trust.reviewed_config(cli,ROOT,command)
    source=files();assert source==policy['source_hashes']
    # APatch can update its registry. Restore the common, pre-verification checkout.
    registry=ROOT/'.apatch/specs/SPEC-PUBLIC.json';before=registry.read_bytes()
    raw,detail=make_feedback(arm,policy);registry.write_bytes(before)
    text=json.dumps(raw,sort_keys=True)
    save(PRIVATE/'initial.json',{'raw':raw,'native':detail,'prefix_sha':h(PREFIX.encode()),'text':text,'subject_hashes':source})
    (PRIVATE/'prompt.txt').write_text(PREFIX+text+'\n')
    save(PRIVATE/'last.json',source)
    subprocess.run(['git','add','-A'],cwd=ROOT,check=True)
    subprocess.run(['git','-c','user.name=Trial','-c','user.email=trial@example.invalid','commit','-qm','Frozen proposed revision'],cwd=ROOT,check=True)
def post():
    event=json.load(sys.stdin)
    with (PRIVATE/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        now=files()
        if now!=read(PRIVATE/'last.json'):
            patch=subprocess.check_output(['git','diff','--no-ext-diff','--binary','HEAD','--',(PRIVATE/'domain').read_text()],cwd=ROOT,text=True)
            new={p:(ROOT/p).read_text() for p in now if p not in read(PRIVATE/'initial.json')['subject_hashes']}
            with (PRIVATE/'edits.jsonl').open('a') as f:f.write(json.dumps({'files':now,'patch':patch,'new_files':new,'tool':event.get('tool_name')})+'\n')
            save(PRIVATE/'last.json',now)
    print('{}')
def finish(task,arm):
    ini=read(PRIVATE/'initial.json');edits=PRIVATE/'edits.jsonl';ev=[]
    for p in sorted((Path(os.environ['CODEX_HOME'])/'sessions').rglob('*.jsonl')):
        for line in p.read_text().splitlines():
            v=json.loads(line);data=v.get('payload',{});kind=data.get('type')
            if v['type']=='turn_context':ev.append(['model',data.get('model')])
            if v['type']=='response_item' and data.get('role')=='user' and any(ini['text'] in t.get('text','') for t in data.get('content',[]) if isinstance(t,dict)):ev.append(['delivered'])
            if v['type']=='response_item' and kind in ('function_call','custom_tool_call'):
                if data.get('name')=='exec_command':
                    try: cmd=json.loads(data.get('arguments','')).get('cmd','')
                    except ValueError:cmd=''
                    ev.append(['tool',data.get('name'),cmd[:1400]])
                else:ev.append(['tool',data.get('name')])
            if v['type']=='event_msg' and kind=='task_complete':ev.append(['completed'])
    save(Path(os.environ['GITHUB_WORKSPACE'])/('trial-'+task+'-'+arm+'.json'),{'task':task,'arm':arm,'model_step':os.environ['MODEL_STEP'],'github_sha':os.environ['GITHUB_SHA'],'initial':ini,'events':ev,'edits':[json.loads(l) for l in edits.read_text().splitlines()] if edits.exists() else [],'final_files':files(),'dirty':subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True).splitlines()})

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare(sys.argv[2],sys.argv[3],'--local' in sys.argv)
    elif sys.argv[1]=='finish':finish(sys.argv[2],sys.argv[3])
    else:post()
