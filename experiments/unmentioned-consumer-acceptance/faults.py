"""Declared seeded negative controls, applied to the real parent implementation."""

import ast


def inject(root, task):
    p = root / "more_itertools/more.py"
    s = p.read_text()
    func = {"spy": "spy", "window": "windowed", "last": "last"}[task]
    node = next(n for n in ast.parse(s).body if getattr(n, "name", None) == func)
    if task == "spy":
        a = "return head.copy(), chain(head, it)"
        b = "return head.copy(), islice(chain(head, it), 1, None)"
        assert s.count(a) == 1
        s = s.replace(a, b)
    elif task == "window":
        lines = s.splitlines(keepends=True)
        lines[node.lineno - 1] = lines[node.lineno - 1].replace(
            "def windowed(", "def _raw_windows("
        )
        wrapper = """

def windowed(seq, n, fillvalue=None, step=1):
    windows = _raw_windows(seq, n, fillvalue, step)
    if step >= n or n <= 1:
        yield from windows
        return
    empty = object()
    previous = next(windows, empty)
    for item in windows:
        yield previous
        previous = item
"""
        lines.insert(node.end_lineno, wrapper + "\n")
        s = "".join(lines)
    else:
        idx = node.body[0].end_lineno
        code = "    from operator import length_hint\n    if length_hint(iterable, 0) == 0:\n        iterable = ()\n"
        lines = s.splitlines(keepends=True)
        lines.insert(idx, code)
        s = "".join(lines)
    p.write_text(s)
