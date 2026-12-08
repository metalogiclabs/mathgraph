"""Actual MathGraph service + native fixture; separate from the synthetic demo and COSMOS runtime."""
import importlib.util
import json
import os
import sqlite3
from contextlib import closing
import secrets
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from test_bridge import b

if importlib.util.find_spec('mathgraph_check') is None:
    raise unittest.SkipTest('MathGraph checkout unavailable; real-service gate not executed')

from mathgraph_check import codex_hook as hook
from mathgraph_check.assurance_client import collect, request
from mathgraph_check.assurance_service import make_server


class RealServiceTest(unittest.TestCase):
    def test_native_service_projection(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'consumer'
            root.mkdir()
            state = Path(d) / 'adoption'
            checker = Path(d) / 'checker'
            def git(*args):
                return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.PIPE).decode().strip()
            git('init', '-q'); git('config', 'user.email', 'test@example.invalid'); git('config', 'user.name', 'Integration test')
            labels = {key: key + ' retains its expected frame disposition' for key in b.CLAIMS}
            for key in labels:
                (root / key).write_text('preserved')
            manifest = root / hook.MANIFEST
            manifest.parent.mkdir()
            manifest.write_text(json.dumps({'version': 1, 'claims': labels,
                'routes': [{'conclusion': key, 'inputs': [key]} for key in labels]}))
            checker.write_text('#!' + sys.executable + '\nimport json,pathlib,sys\n'
                'actual=pathlib.Path(sys.argv[1]).read_text()\n'
                'print(json.dumps({"expected":"preserved","observed":actual}))\n'
                'sys.exit(0 if actual=="preserved" else 1)\n')
            checker.chmod(0o755)
            git('add', '.'); git('commit', '-qm', 'baseline')
            hook.adopt(root, state, checker, 3)
            server = make_server(Path(d) / 'assurance.sqlite', secrets.token_urlsafe(32), port=0)
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                creds = server.store.create_project('nyx-frames', 'Native fixture', 'example/consumer')
                origin = 'http://127.0.0.1:' + str(server.server_port)
                endpoint = '/api/v1/projects/nyx-frames/branches/main/events'
                parent, previous = None, None
                def observe(reason, reviewed=False):
                    nonlocal parent, previous
                    data = collect(state, previous=previous, purpose='Fixture frame disposition',
                                   unresolved=['Mission adequacy not established'])
                    event = request(origin, endpoint, creds['write_token'],
                                    {'parent': parent, 'kind': 'observation', 'reason': reason, 'reviewed': reviewed, **data})
                    parent, previous = event['id'], data['contract']
                    return event
                def project(event):
                    return b.poll(dict(MATHGRAPH_URL=origin, MATHGRAPH_PROJECT='nyx-frames', MATHGRAPH_BRANCH='main',
                        MATHGRAPH_REVISION=event['source']['commit'], MATHGRAPH_CONTRACT=event['contract_version'],
                        MATHGRAPH_READ_TOKEN=creds['read_token']))
                baseline = observe('baseline', True)
                self.assertEqual(project(baseline)['STATUS'], 1)
                (root / 'filtered').write_text('wrong-frame'); git('add', '.'); git('commit', '-qm', 'induced fault')
                failed = observe('induced fault')
                self.assertEqual(project(failed)['FILTERED'], 2)
                self.assertEqual(project(failed)['HOMOGENEOUS'], 1)
                self.assertEqual(project(baseline)['STATUS'], 0)
                (root / 'filtered').write_text('preserved'); git('add', '.'); git('commit', '-qm', 'restore')
                restored = observe('restored')
                self.assertEqual(project(restored)['STATUS'], 1)
                withdrawn = request(origin, endpoint, creds['write_token'], {'parent': parent, 'kind': 'withdrawal',
                    'reason': 'withdraw filtered evidence', 'paths': ['filtered']})
                parent = withdrawn['id']
                data = project(withdrawn)
                self.assertEqual([data[k] for k in ('STATUS','HOMOGENEOUS','MIXED','FILTERED')], [0,1,1,0])
                fresh = observe('fresh replay')
                self.assertEqual(project(fresh)['STATUS'], 1)
                self.assertEqual(project(restored)['OUTCOME'], 'UNRESOLVED')
                # Optional, isolated CI-only fixture; never a release artifact or real credential.
                export = os.environ.get('MATHGRAPH_QUALIFICATION_FIXTURE')
                if export:
                    directory = Path(export)
                    directory.mkdir(mode=0o700)
                    with closing(sqlite3.connect(Path(d) / 'assurance.sqlite')) as src:
                        with closing(sqlite3.connect(directory / 'assurance.sqlite')) as dst:
                            src.backup(dst)
                    config = directory / 'pins.json'
                    config.write_text(json.dumps({'revision': fresh['source']['commit'],
                        'contract': fresh['contract_version'], 'head': fresh['id'],
                        'read_token': creds['read_token']}))
                    config.chmod(0o600)
            finally:
                server.shutdown(); server.server_close(); thread.join()
