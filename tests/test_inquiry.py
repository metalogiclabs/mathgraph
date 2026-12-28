import unittest
from mathgraph_check.inquiry import discover

class InquiryTests(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(discover([],[])["status"],"inconsistent")
        self.assertEqual(discover([[],[]],[0,1])["status"],"insufficient menu")
        self.assertEqual(discover([[True],[False]],[1,1])["basis"],[])
        a = [[True,False],[False,True]]
        self.assertEqual(discover(a,[0,1])["basis"][0]["columns"],[0,1])
        with self.assertRaises(ValueError):
            discover([[False],[]],[0,1])

    def test_nonsingleton(self):
        rows=[[i==j for i in range(3)] for j in range(3)]
        x=discover(rows,[0,1,2])
        self.assertEqual(len(x["basis"]),2)
        self.assertFalse(any(q["mandatory"] for q in x["basis"]))
