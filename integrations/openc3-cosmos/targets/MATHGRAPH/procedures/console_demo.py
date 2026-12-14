"""One button = one synthetic observation; no service, credentials or hardware."""
import os
from openc3.script import inject_tlm, load_utility
load_utility('MATHGRAPH/lib/bridge.py')
load_utility('MATHGRAPH/lib/console.py')

stages = {'baseline': 0, 'violation': 1, 'withdraw': 3, 'restore': 4}
stage = os.environ.get('MATHGRAPH_DEMO_STAGE', '')
if stage not in stages:
    raise ValueError('Select a supported synthetic stage')
sample = list(demo())[stages[stage]]
inject_tlm('MATHGRAPH', 'CONSOLE_DEMO',
           {'PACKET_ID': 3, 'SNAPSHOT': console_snapshot('demo', sample)}, type='RAW')
print('MATHGRAPH_CONSOLE_DEMO ' + stage)
