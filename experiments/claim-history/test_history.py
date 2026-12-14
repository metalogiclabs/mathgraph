"""Exercise refusal on incomplete history, a changed caller result and failed controls."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from replay import verify

rows = json.loads(Path(sys.argv.pop()).read_bytes())["rows"]


class ReceiptTests(unittest.TestCase):
    def test_qualified(self):
        verify(rows)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            verify(rows[:-1])

    def test_changed_evidence(self):
        for index, field in [(1, "lookup"), (42, "equality"), (20, "small_control"), (0, "builtin_control")]:
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                changed = deepcopy(rows)
                changed[index]["observed"][field] = None
                verify(changed)


if __name__ == "__main__":
    unittest.main()
