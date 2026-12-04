import unittest

from call_forms import Unobservable, discover, observe


def original(data, /, size, step=1):
    """Use a fixed finite input.

    >>> list(example([2, 4], 2, 1))
    [4, 6]
    """
    return iter(x + size for x in data[::step])


class CallFormsTests(unittest.TestCase):
    def test_positional_only_keyword_and_old_equivalence(self):
        cases = discover(original, "example")
        self.assertEqual(len(cases), 3)
        self.assertEqual(
            sorted(len(c["input"]["args"]) for c in cases.values()), [1, 2, 3]
        )
        self.assertFalse(any("data" in c["input"]["kwargs"] for c in cases.values()))

    def test_forwarded_alias_and_renamed_parameter(self):
        def alias(data, count=1, **kw):
            return original(data, kw.get("size", count), kw.get("step", 1))

        def wrong(data, count=1, **kw):
            return original(data, count, kw.get("step", 1))

        def extension(data, size, step=1, extra=None):
            return original(data, size, step)

        sample = next(
            c
            for c in discover(original, "example").values()
            if "size" in c["input"]["kwargs"]
        )
        for f in [alias, extension]:
            self.assertEqual(observe(f, sample["input"]), sample["expected"])
        self.assertNotEqual(observe(wrong, sample["input"]), sample["expected"])

    def test_no_literals_yields_no_cases(self):
        def some(data):
            """>>> example(variable)"""
            return data

        self.assertEqual(discover(some, "example"), {})

    def test_over_limit_is_unobservable(self):
        with self.assertRaises(Unobservable):
            observe(lambda: iter(range(101)), {"args": [], "kwargs": {}})

    def test_nested_type_distinction(self):
        self.assertNotEqual(
            observe(lambda: [(1,)], {"args": [], "kwargs": {}}),
            observe(lambda: [[1]], {"args": [], "kwargs": {}}),
        )


if __name__ == "__main__":
    unittest.main()
