"""Count exact linear systems attempted, including development, without retuning."""
from unittest.mock import patch
from mathgraph_check import recursive as engine
from trial import N, dev, tests, scratch, check

parent = engine.SEED
for index, source in enumerate(dev):
    prefix = list(map(source, range(N)))
    with patch.object(engine, "solve", wraps=engine.solve) as count:
        schema, model = engine.grow(parent, prefix)
        development = count.call_count
    inherited = conventional = 0
    for task in tests[index]:
        data = list(map(task, range(N)))
        with patch.object(engine, "solve", wraps=engine.solve) as count:
            a = engine.fit(schema, data)
            inherited += count.call_count
        with patch.object(engine, "solve", wraps=engine.solve) as count:
            b = scratch(data)
            conventional += count.call_count
        check(a == b)
    check((development, inherited, conventional) == [(62, 5, 78), (11, 18, 90), (157, 18, 162)][index])
    print(index+1, development, inherited, conventional)
    parent = schema
