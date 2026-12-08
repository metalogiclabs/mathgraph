from openc3.script import get_tlm_packet, inject_tlm, load_utility, tlm_raw, wait
load_utility('MATHGRAPH/lib/bridge.py')
load_utility('MATHGRAPH/lib/freshness.py')
for sample in demo():
    inject_tlm('MATHGRAPH', 'DEMO_STATUS', {'PACKET_ID': 1, **sample}, type='RAW')
    # Check the current value table, not just the values sent by the script.
    for attempt in range(10):
        wait(0.5)
        if (tlm_raw('MATHGRAPH DEMO_STATUS REASON') == sample['REASON'] and
                all(tlm_raw('MATHGRAPH DEMO_STATUS ' + key) == sample[key]
                    for key in ('STATUS', 'HOMOGENEOUS', 'MIXED', 'FILTERED'))):
            break
    else:
        raise RuntimeError('COSMOS demo telemetry readback mismatch')
    print('MATHGRAPH_DEMO_READBACK ' + sample['REASON'])
    wait(3)

# Native staleness probe on the synthetic packet only. No recorded evidence is forged.
rows = get_tlm_packet('MATHGRAPH', 'DEMO_STATUS', type='RAW', stale_time=LEASE_SECONDS)
values, reason = freshness_rows(rows)
if reason or values['STATUS'] != 1:
    raise RuntimeError('Native fresh sample was not admitted')
print('MATHGRAPH_NATIVE_FRESHNESS FRESH')
wait(LEASE_SECONDS + 2)
rows = get_tlm_packet('MATHGRAPH', 'DEMO_STATUS', type='RAW', stale_time=LEASE_SECONDS)
if not any(row[0] == 'STATUS' and row[1] == 1 and row[2] == 'STALE' for row in rows):
    raise RuntimeError('Native CVT did not expose stale historical PASS')
if freshness_rows(rows)[1] != 'PUBLISHER_STALE':
    raise RuntimeError('Consumer did not withdraw stale sample')
print('MATHGRAPH_NATIVE_FRESHNESS WITHDRAWN')
