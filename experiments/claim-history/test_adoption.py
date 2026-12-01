import json
from pathlib import Path
import tempfile
import unittest

from adoption import CLAIM, CLAIM_PATH, EXPECTED, classify, plan


class AdoptionTests(unittest.TestCase):
    def test_proposal_then_adoption_then_attempted_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, head = Path(tmp, "base"), Path(tmp, "head")
            self.assertEqual(plan(base, head), "AVAILABLE")
            for directory in (head, base):
                path = directory / CLAIM_PATH
                path.parent.mkdir(parents=True)
                path.write_text(json.dumps(CLAIM))
                self.assertEqual(plan(base, head), "PROPOSED" if directory == head else "ADOPTED")
            (head / CLAIM_PATH).unlink()
            self.assertEqual(plan(base, head), "ADOPTED / declaration change proposed")

    def test_measurement(self):
        self.assertEqual(classify(EXPECTED), "PASS")
        self.assertEqual(classify(dict(EXPECTED, lookup="OverflowError")), "FAIL")
        for data in ({}, dict(EXPECTED, builtin_control="broken"), dict(EXPECTED, equality=1)):
            self.assertEqual(classify(data), "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
