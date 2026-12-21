"""Infer a bounded subsequential transducer from a complete observation table."""
import itertools
import json
import os
import sys


def apply(model, word):
    state = 0
    output = [model["initial"]]
    for symbol in word:
        state, emitted = model["states"][state]["step"][symbol]
        output.append(emitted)
    return "".join(output) + model["states"][state]["final"]


def infer(samples):
    if not isinstance(samples, dict) or not samples or len(samples) > 4096:
        raise ValueError("need a finite observation table")
    if any(not isinstance(y, str) or len(y) > 256 or len(x) > 5 for x, y in samples.items()):
        raise ValueError("expected short string observations")
    alphabet = sorted(set("".join(samples)))
    if not alphabet or sum(len(alphabet)**i for i in range(6)) != len(samples):
        raise ValueError("supply every word through length five")

    def words(n):
        return ["".join(p) for i in range(n+1) for p in itertools.product(alphabet, repeat=i)]

    def row(p):
        values = [samples[p+s] for s in words(2)]
        common = os.path.commonprefix(values)
        return common, tuple(v[len(common):] for v in values)

    reps = {}
    for p in words(2):
        reps.setdefault(row(p)[1], p)
    keys = list(reps)
    states = []
    for signature, p in reps.items():
        edges = {}
        prefix = row(p)[0]
        for symbol in alphabet:
            longer, target = row(p+symbol)
            if target not in reps or not longer.startswith(prefix):
                raise ValueError("insufficient residual coverage")
            edges[symbol] = [keys.index(target), longer[len(prefix):]]
        states.append(dict(prefix=p, step=edges, final=signature[0]))
    model = dict(initial=row("")[0], states=states)
    if any(apply(model, x) != y for x, y in samples.items()):
        raise ValueError("candidate fails replay")
    return model


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate observation")
    return result


def main():
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw) > 1048576:
            raise ValueError("input too large")
        model = infer(json.loads(raw, object_pairs_hook=unique))
    except (ValueError, RecursionError) as exc:
        print(json.dumps(dict(status="UNKNOWN", error=str(exc))))
        return 2
    print(json.dumps(dict(status="CANDIDATE", authority="advisory", model=model)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
