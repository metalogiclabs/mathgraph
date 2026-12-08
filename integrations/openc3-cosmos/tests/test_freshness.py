import copy
import importlib.util
import itertools
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / 'targets/MATHGRAPH/lib/freshness.py'
if not path.is_file():
    path = Path(__file__).with_name('freshness.py')
spec = importlib.util.spec_from_file_location('freshness', path)
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
NOW, REV, CONTRACT, HEAD = 1800000000, 'a'*40, 'b'*64, 'c'*64


def rows(states=(1, 1, 1)):
    overall = 0 if 0 in states else 2 if 2 in states else 1
    values = dict(zip(f.VERDICTS, (overall, *states)))
    values.update(HEAD=HEAD, REVISION=REV, CONTRACT=CONTRACT, REASON='RECORDED_NOT_LIVE',
                  OUTCOME='UNRESOLVED', POLL_SECONDS=NOW-1, RECEIVED_TIMESECONDS=NOW-0.5)
    return [[k, v, None] for k, v in values.items()]


def effective(data, rev=REV, contract=CONTRACT, **kwargs):
    return f.effective_recorded(data, rev, contract, now=NOW, **kwargs)


class FreshnessTests(unittest.TestCase):
    def assertUnknown(self, result, reason):
        self.assertEqual([result[k] for k in f.VERDICTS], [0]*4)
        self.assertEqual((result['HEAD'], result['REASON'], result['OUTCOME']), ('', reason, 'UNRESOLVED'))

    def test_all_claim_states(self):
        for states in itertools.product(range(3), repeat=3):
            with self.subTest(states=states):
                r = effective(rows(states))
                self.assertEqual([r[k] for k in f.VERDICTS[1:]], list(states))
                self.assertEqual(r['HEAD'], HEAD)
                self.assertEqual(r['REASON'], 'RECORDED_NOT_LIVE')

    def test_native_stale_and_recovery(self):
        data = rows()
        for i in range(len(data)):
            stale = copy.deepcopy(data)
            stale[i][2] = 'STALE'
            self.assertUnknown(effective(stale), 'PUBLISHER_STALE')
        self.assertEqual(effective(data)['STATUS'], 1)
        self.assertEqual(effective(rows((1, 1, 0)))['FILTERED'], 0)
        self.assertEqual(effective(rows())['STATUS'], 1)

    def test_times_and_replay(self):
        for key in ('POLL_SECONDS', 'RECEIVED_TIMESECONDS'):
            for value, reason in ((NOW-31, 'PUBLISHER_STALE'), (NOW+3, 'INVALID_TIME'),
                                  (0, 'INVALID_TIME'), (True, 'INVALID_TIME'),
                                  (float('nan'), 'INVALID_TIME'), (10**500, 'INVALID_TIME')):
                data = rows()
                next(r for r in data if r[0] == key)[1] = value
                self.assertUnknown(effective(data), reason)
            data = rows()
            next(r for r in data if r[0] == key)[1] = NOW-30
            self.assertEqual(effective(data)['STATUS'], 1)
        for lease in (0, 31, True, 1.5):
            self.assertUnknown(effective(rows(), max_age=lease), 'INVALID_LEASE')

    def test_malformed_and_identity_controls(self):
        self.assertUnknown(effective(None), 'READ_UNAVAILABLE')
        for data in ([], rows()[:-1], rows()+[rows()[0]], rows()+[['bad']],
                     [[1, 2, None]]+rows(), [[r[0], r[1], 17] for r in rows()]):
            self.assertUnknown(effective(data), 'MALFORMED_READBACK')
        self.assertUnknown(effective(rows(), rev=''), 'PIN_REQUIRED')
        self.assertUnknown(effective(rows(), rev='d'*40), 'IDENTITY_MISMATCH')
        self.assertUnknown(effective(rows(), contract='d'*64), 'IDENTITY_MISMATCH')
        for key, value, reason in (('REASON', 'SYNTHETIC_BASELINE', 'NO_CURRENT_EVIDENCE'),
                                   ('HEAD', '', 'NO_CURRENT_EVIDENCE'), ('OUTCOME', 'SAFE', 'NO_CURRENT_EVIDENCE'),
                                   ('STATUS', True, 'INVALID_VERDICT'), ('STATUS', 2, 'AGGREGATE_MISMATCH')):
            data = rows()
            next(r for r in data if r[0] == key)[1] = value
            self.assertUnknown(effective(data), reason)


if __name__ == '__main__':
    unittest.main()
