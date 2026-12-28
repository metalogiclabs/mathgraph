import unittest
from math import inf, nan
from mathgraph_check.pkc import encode


class TestRepair(unittest.TestCase):
    def test_half_turn(self):
        a = (0., 1., 0., 0.)
        b = (0., -1., 0., 0.)
        self.assertEqual(encode(a), encode(b))
        self.assertNotEqual(encode(a, tuple), encode(b, tuple))
        self.assertEqual(encode(a, tuple).representative(), b)
        self.assertEqual(encode(b, tuple).representative(), a)

    def test_selective(self):
        for q in [(1,0,0,0), (0,1,0,0), (.5,-.5,.5,-.5)]:
            r = lambda p: p[0]
            other = tuple(-v for v in q)
            self.assertEqual(encode(q, r) == encode(other, r), q[0] == 0)
            self.assertEqual(encode(q, r).representative()[0], r(q))

    def test_invalid(self):
        for w in [inf, -inf, nan, 0, 2, 1+1e-12]:
            with self.assertRaises(ValueError):
                encode((w,0,0,0), tuple)

    def test_finite_width(self):
        from mathgraph_check.repair import Repair

        for n in range(1, 34):
            table = Repair.fit([(0,i) for i in range(n)] + [(1,7)]*2)
            self.assertEqual(table.bits, (n-1).bit_length())
            for i in range(n):
                self.assertEqual(table.read(0,table.tag(0,i)), i)
            with self.assertRaises(ValueError):
                table.tag(0,n)
            with self.assertRaises(IndexError):
                table.read(0,-1)
            with self.assertRaises(IndexError):
                table.read(1,1)
            with self.assertRaises(KeyError):
                table.read(2,0)
