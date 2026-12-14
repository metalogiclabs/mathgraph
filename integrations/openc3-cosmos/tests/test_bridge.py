import copy
import importlib.util
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

spec = importlib.util.spec_from_file_location('bridge', Path(__file__).resolve().parents[1] / 'targets/MATHGRAPH/lib/bridge.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
REV, CONTRACT, HEAD = 'a' * 40, 'b' * 64, 'c' * 64
NOW = 1800000000


def snapshot(states=('PASS', 'PASS', 'PASS')):
    aggregate = 'UNKNOWN' if 'UNKNOWN' in states else 'FAIL' if 'FAIL' in states else 'PASS'
    return {'head': HEAD, 'status': aggregate, 'outcome_status': 'UNRESOLVED',
            'event': {'id': HEAD, 'project': 'nyx-frames', 'branch': 'main', 'source': {'commit': REV, 'dirty': False},
                      'contract_version': CONTRACT, 'at_ns': NOW * 1_000_000_000},
            'claims': {k: {'status': v} for k, v in zip(b.CLAIMS, states)}}


def projection(s, **kwargs):
    return b.project(s, 'nyx-frames', 'main', kwargs.get('revision', REV), kwargs.get('contract', CONTRACT), now=NOW)


class BridgeTests(unittest.TestCase):
    def test_demo(self):
        rows = list(b.demo())
        self.assertEqual([r['STATUS'] for r in rows], [1, 2, 1, 0, 1])
        self.assertEqual([rows[3][k] for k in ('HOMOGENEOUS', 'MIXED', 'FILTERED')], [1, 1, 0])
        self.assertTrue(all(not r['HEAD'] and r['REASON'].startswith('SYNTHETIC_') for r in rows))

    def test_projection_all_combinations(self):
        import itertools
        for states in itertools.product(b.CODES, repeat=3):
            with self.subTest(states=states):
                r = projection(snapshot(states))
                self.assertEqual([r[k.upper()] for k in b.CLAIMS], [b.CODES[s] for s in states])
                self.assertEqual(r['STATUS'], b.CODES[snapshot(states)['status']])
                self.assertEqual(r['OUTCOME'], 'UNRESOLVED')
                self.assertEqual(r['HEAD'], HEAD)

    def test_bad_pins(self):
        for params in ({'revision': ''}, {'revision': 'd' * 40}, {'contract': ''}, {'contract': 'd' * 64}):
            with self.subTest(params=params):
                self.assertEqual(projection(snapshot(), **params)['STATUS'], 0)

    def test_corruption_controls(self):
        def corrupt(path, value):
            data = copy.deepcopy(snapshot())
            dest = data
            for key in path[:-1]:
                dest = dest[key]
            dest[path[-1]] = value
            return data
        mutations = [(('head',), 'd'*64), (('event','project'), 'elsewhere'), (('event','branch'), 'other'),
                     (('event','source','dirty'), True), (('event','source','dirty'), 0),
                     (('event','source','commit'), 'd'*40), (('event','contract_version'), 'd'*64),
                     (('event','at_ns'), -1), (('event','at_ns'), (NOW+100)*10**9),
                     (('claims','mixed','status'), 'OK'), (('claims','mixed','status'), []),
                     (('status',), 'FAIL'), (('outcome_status',), 'SAFE'), (('claims',), {}),
                     (('event',), None)]
        for path, value in mutations:
            with self.subTest(path=path,value=value):
                r = projection(corrupt(path, value))
                self.assertEqual([r[k] for k in ('STATUS','HOMOGENEOUS','MIXED','FILTERED')], [0]*4)
                self.assertEqual(r['HEAD'], '')

    def test_missing_and_unavailable(self):
        self.assertEqual(projection({'status':'UNKNOWN', 'head':None, 'claims':{}})['STATUS'], 0)
        env = dict(MATHGRAPH_REVISION=REV, MATHGRAPH_CONTRACT=CONTRACT)
        def bad(*args): raise OSError('secret must never surface')
        self.assertEqual(b.poll(env, bad)['REASON'], 'READ_UNAVAILABLE')
        self.assertEqual(b.poll({})['REASON'], 'PIN_REQUIRED')

    def test_credential_file_lifecycle(self):
        import tempfile
        from unittest.mock import patch
        seen = []
        def reader(origin, project, branch, revision, token):
            seen.append(token)
            if token not in ('fixture-A', 'fixture-B'):
                raise ValueError('read refused')
            return snapshot()
        with tempfile.TemporaryDirectory() as directory, patch.object(b.time, 'time', return_value=NOW):
            path = Path(directory) / 'read-token'
            env = dict(MATHGRAPH_PROJECT='nyx-frames', MATHGRAPH_BRANCH='main',
                       MATHGRAPH_REVISION=REV, MATHGRAPH_CONTRACT=CONTRACT,
                       MATHGRAPH_READ_TOKEN_FILE=str(path))
            def poll():
                return b.poll(env, reader)
            self.assertEqual(poll()['STATUS'], 0)
            path.write_bytes(b'fixture-A\n')
            self.assertEqual(poll()['STATUS'], 1)
            path.write_bytes(b'fixture-B\r\n')
            self.assertEqual(poll()['STATUS'], 1)
            self.assertEqual(seen, ['fixture-A', 'fixture-B'])
            env['MATHGRAPH_READ_TOKEN'] = 'fixture-A'
            self.assertEqual(poll()['STATUS'], 0)
            del env['MATHGRAPH_READ_TOKEN']
            for invalid in (b'', b'a b', b'a\nb', b'\xff', b'x' * 4097, b'fixture-C'):
                with self.subTest(invalid_length=len(invalid)):
                    path.write_bytes(invalid)
                    result = poll()
                    self.assertEqual(result['REASON'], 'READ_UNAVAILABLE')
                    self.assertEqual(result['STATUS'], 0)
                    self.assertEqual(result['HEAD'], '')
                    self.assertNotIn('fixture-', json.dumps(result))
            path.unlink()
            self.assertEqual(poll()['STATUS'], 0)
            path.write_bytes(b'fixture-A')
            self.assertEqual(poll()['STATUS'], 1)

    def test_http_get_and_no_redirect(self):
        seen = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                seen.append((self.path, self.headers.get('Authorization')))
                if self.headers.get('Authorization') == 'Bearer redirect':
                    self.send_response(302); self.send_header('Location', '/other'); self.end_headers(); return
                if self.headers.get('Authorization') != 'Bearer test-read-token':
                    self.send_response(401); self.end_headers(); return
                self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(snapshot()).encode())
        server = HTTPServer(('127.0.0.1',0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        origin = 'http://127.0.0.1:' + str(server.server_port)
        self.assertEqual(b.read_snapshot(origin,'nyx-frames','main',REV,'test-read-token'), snapshot())
        self.assertEqual(seen[0], ('/api/v1/projects/nyx-frames/branches/main?revision='+REV, 'Bearer test-read-token'))
        for token in ('invalid','redirect'):
            with self.assertRaises(Exception): b.read_snapshot(origin,'nyx-frames','main',REV,token)
        self.assertEqual(len(seen),3)
        with self.assertRaises(ValueError): b.read_snapshot('http://example.com','nyx-frames','main',REV,'token')


if __name__ == '__main__': unittest.main()
