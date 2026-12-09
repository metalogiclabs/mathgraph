"""Read recorded observations independently; publish only a short-lived display receipt."""
import os
import time
from openc3.script import get_tlm_packet, inject_tlm, load_utility, wait, set_line_delay
# Keep Script Runner tracing and stop controls, but remove the default
# per-line pacing from the freshness-critical continuous observation.
set_line_delay(0.0)
load_utility('MATHGRAPH/lib/freshness.py')
load_utility('MATHGRAPH/lib/console.py')

revision = os.environ.get('MATHGRAPH_REVISION', '')
contract = os.environ.get('MATHGRAPH_CONTRACT', '')
while True:
    try:
        rows = get_tlm_packet('MATHGRAPH', 'RECORDED_STATUS', type='RAW', stale_time=LEASE_SECONDS)
    except Exception:
        rows = None
    now = time.time()
    effective = effective_recorded(rows, revision, contract, now=now)
    values, problem = freshness_rows(rows, now=now)
    admitted = not problem and effective['REASON'] == 'RECORDED_NOT_LIVE'
    deadline = min(values['POLL_SECONDS'], values['RECEIVED_TIMESECONDS']) + LEASE_SECONDS if admitted else None
    snapshot = console_snapshot('recorded', effective, now=now, deadline=deadline,
                                revision=revision if admitted else '', contract=contract if admitted else '')
    inject_tlm('MATHGRAPH', 'CONSOLE_RECORDED',
               {'PACKET_ID': 4, 'SNAPSHOT': snapshot}, type='RAW')
    if os.environ.get('MATHGRAPH_CONSOLE_ONCE') == '1':
        break
    wait(2)
