from openc3.script import inject_tlm, load_utility, tlm_raw, wait
load_utility('MATHGRAPH/lib/bridge.py')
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
