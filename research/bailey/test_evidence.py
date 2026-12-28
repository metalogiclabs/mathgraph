import itertools
import unittest
from verifier import Bounds, certify, forecast, range_veto


class Tests(unittest.TestCase):
    def test_one_hidden_pair(self):
        for c,expected in [(.03,1),(.07,0),(.089,-1)]:
            visible=[((.65,0),(.18,0,.0005))]
            self.assertEqual(forecast(visible,lambda i:(-2*c,0,0)),(expected,[0]))

    def test_noninterference(self):
        def forbidden(i):
            self.fail('opened an unnecessary cross term')
        self.assertEqual(forecast([],forbidden),(-1,[]))
        self.assertEqual(forecast([((7,0),(.01,0,.001))],forbidden),(-1,[]))
        self.assertEqual(forecast([((0,0),(.01,0,.001))],forbidden),(1,[]))

    def test_boundaries(self):
        for n in (4,25):
            self.assertIsNone(certify([Bounds(n,n,n,n)]))
        self.assertIsNone(certify([Bounds(1,1,2,2)]*2))

    def test_box_soundness(self):
        # Independent oracle on every vertex of a small score box.
        boxes=[Bounds(a,b,c,d) for a,b in [(1,3),(2,5),(5,24),(10,26),(26,30)]
               for c,d in [(0,1),(2,4),(0,5)]]
        for rows in itertools.product(boxes,repeat=2):
            answer=certify(rows)
            if answer is None:
                continue
            choices=[list(itertools.product([r.low,r.high],[r.score_low,r.score_high]))
                     for r in rows]
            for case in itertools.product(*choices):
                inside=[(s,j+1) for j,(n,s) in enumerate(case) if n<4]
                native=min(inside)[1] if inside else (-1 if min(n for n,_ in case)>25 else 0)
                self.assertEqual(answer,native)

    def test_range_boundary(self):
        self.assertFalse(range_veto(1,1.05,.025))
        self.assertTrue(range_veto(1,1.051,.025))
        with self.assertRaises(ValueError):
            range_veto(1,1,-1)
