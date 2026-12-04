"""Fixed public consumer adapters shared across all three editing requests."""

import random

APIS = (
    "unzip",
    "adjacent",
    "locate",
    "replace",
    "nth_or_last",
    "combination_index",
    "powerset",
)


def public_scenes():
    rng = random.Random(317094)
    for i in range(10):
        n = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)[i]
        yield {
            "vals": [rng.choice([-2, -1, 0, 1, 2]) for _ in range(n)],
            "k": i % 4 + 1,
            "d": i % 3,
            "width": 1 + i % 3,
            "nth": i % 8,
            "one_shot": i % 2 == 0,
            "revcols": i % 3 == 0,
            "choose": [j for j in range(n) if (i + j) % 3 == 0],
        }


def evaluate(m, api, s):
    vals = s["vals"]
    wrap = iter if s["one_shot"] else list
    k = s["k"]
    if api == "unzip":
        rows = [tuple(x + j * 31 for j in range(s["width"])) for x in vals]
        cols = m.unzip(wrap(rows))
        order = list(range(len(cols)))
        if s["revcols"]:
            order.reverse()
        out = [None] * len(cols)
        for i in order:
            out[i] = list(cols[i])
        return out
    if api == "adjacent":
        return [
            list(p) for p in m.adjacent(lambda x: x == 0, wrap(vals), distance=s["d"])
        ]
    if api == "locate":
        return list(
            m.locate(
                wrap(vals),
                lambda *w: all(isinstance(a, int) for a in w) and sum(w) == 0,
                window_size=k,
            )
        )
    if api == "replace":
        return list(
            m.replace(
                wrap(vals), lambda *w: all(a == 0 for a in w), [47, 48], window_size=k
            )
        )
    if api == "nth_or_last":
        return m.nth_or_last(wrap(vals), s["nth"], default=65537)
    if api == "combination_index":
        pool = list(range(len(vals)))
        return m.combination_index(tuple(s["choose"]), wrap(pool))
    if api == "powerset":
        return [list(x) for x in m.powerset(wrap(vals[:4]))]
    raise ValueError(api)


def sample(m, api, s):
    try:
        return {"value": evaluate(m, api, s)}
    except Exception as e:
        return {"error": type(e).__name__}
