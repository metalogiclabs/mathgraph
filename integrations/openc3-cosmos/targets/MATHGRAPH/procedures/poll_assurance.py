from openc3.script import inject_tlm, load_utility, wait
load_utility('MATHGRAPH/lib/bridge.py')
# Operator starts/stops this procedure. No spacecraft command is sent.
while True:
    inject_tlm('MATHGRAPH', 'RECORDED_STATUS', {'PACKET_ID': 2, **poll()}, type='RAW')
    wait(5)
