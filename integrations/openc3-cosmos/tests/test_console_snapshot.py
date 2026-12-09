import importlib.util
import json
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'targets/MATHGRAPH/lib/console.py'
spec = importlib.util.spec_from_file_location('console_snapshot', path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ConsoleSnapshotTest(unittest.TestCase):
    def test_demo_selective(self):
        s = {'STATUS': 0, 'HOMOGENEOUS': 1, 'MIXED': 1, 'FILTERED': 0,
             'REASON': 'SYNTHETIC_WITHDRAWAL'}
        r = json.loads(mod.console_snapshot('demo', s, now=1700000000))
        self.assertEqual(r['claims'], [1, 1, 0])
        self.assertEqual(r['expires_ms'] - r['issued_ms'], 30000)

    def test_recorded_deadline_never_extends_source(self):
        s = {'STATUS': 1, 'HOMOGENEOUS': 1, 'MIXED': 1, 'FILTERED': 1,
             'REASON': 'RECORDED_NOT_LIVE', 'HEAD': 'a' * 64}
        r = json.loads(mod.console_snapshot('recorded', s, now=1700000000,
                                          deadline=1700000001, revision='b' * 40, contract='c' * 64))
        self.assertEqual(r['expires_ms'] - r['issued_ms'], 1000)
        r = json.loads(mod.console_snapshot('recorded', s, now=1700000000, deadline=1699999999))
        self.assertEqual(r['status'], 0)
        self.assertEqual(r['reason'], 'PUBLISHER_STALE')
        self.assertEqual(r['head'], '')

    def test_inconsistent_aggregate_rejected(self):
        with self.assertRaises(ValueError):
            mod.console_snapshot('demo', {'STATUS': 1, 'HOMOGENEOUS': 1, 'MIXED': 0, 'FILTERED': 1, 'REASON': 'SYNTHETIC_BASELINE'})
