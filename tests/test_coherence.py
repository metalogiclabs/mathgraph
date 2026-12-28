import unittest
from mathgraph_check.coherence import Source, Case, check, audit, synthesize


class Coherence(unittest.TestCase):
    def test_authority(self):
        for sources in [(),(Source("", "required"),),(Source("A", "open"),),
                        (Source("A","required"), Source("B","forbidden")),
                        (Source("A","forbidden","test","required","override"),)]:
            r = Case("q",1,True,sources)
            self.assertEqual(check(r),"unknown")
            self.assertEqual(synthesize([r]),("authority","q"))

    def test_inventory(self):
        a = Case("a",0,True,(Source("A","required"),))
        for rows in [[],[a],[a,a]]:
            with self.assertRaises(ValueError):
                audit(["a","b"],rows)

    def test_separation(self):
        a = Case("a",0,True,(Source("A","required"),))
        b = Case("b",0,True,(Source("B","forbidden"),))
        self.assertEqual(synthesize([a,b]),("distinguish",("a","b")))
        self.assertEqual(audit(["a","b"],[a,b]),{"a":"pass","b":"excess"})
