"""Independent, read-only Script Runner consumer of recorded assurance."""
import json
import os
import time
from openc3.script import get_tlm_packet, load_utility, wait
load_utility('MATHGRAPH/lib/freshness.py')

# This consumer never injects telemetry and does not need a service credential.
revision = os.environ.get('MATHGRAPH_REVISION', '')
contract = os.environ.get('MATHGRAPH_CONTRACT', '')
while True:
    try:
        rows = get_tlm_packet('MATHGRAPH', 'RECORDED_STATUS', type='RAW', stale_time=LEASE_SECONDS)
    except Exception:
        rows = None
    now = time.time()
    effective = effective_recorded(rows, revision, contract, now=now)
    print('MATHGRAPH_EFFECTIVE ' + json.dumps({'observed_at': now, 'lease_seconds': LEASE_SECONDS, **effective}))
    if os.environ.get('MATHGRAPH_MONITOR_ONCE') == '1':
        break
    wait(5)
