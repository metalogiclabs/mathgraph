"""Atomic display observations; no command or hardware access."""
import json
import math
import time

CONSOLE_LEASE_MS = 30_000
MONITOR_LEASE_MS = 8_000
CONSOLE_KEYS = ('STATUS', 'HOMOGENEOUS', 'MIXED', 'FILTERED')


def console_snapshot(mode, effective, *, now=None, deadline=None, revision='', contract=''):
    now = time.time() if now is None else now
    if not math.isfinite(now) or now <= 0:
        raise ValueError('Invalid observation time')
    issued = int(now * 1000)
    lease = CONSOLE_LEASE_MS if mode == 'demo' else MONITOR_LEASE_MS
    expiry = issued + lease
    if deadline is not None:
        expiry = min(expiry, int(deadline * 1000))
    if mode not in ('demo', 'recorded'):
        raise ValueError('Invalid console mode')
    values = [effective[k] for k in CONSOLE_KEYS]
    if any(type(v) is not int or v not in (0, 1, 2) for v in values):
        raise ValueError('Invalid claim state')
    if values[0] != (0 if 0 in values[1:] else 2 if 2 in values[1:] else 1):
        raise ValueError('Inconsistent aggregate')
    if expiry <= issued:
        values = [0, 0, 0, 0]
        expiry = issued + lease
        effective = {'REASON': 'PUBLISHER_STALE', 'OUTCOME': 'UNRESOLVED'}
        revision = contract = ''
    payload = dict(mode=mode, issued_ms=issued, expires_ms=expiry, status=values[0],
                   claims=values[1:], reason=effective['REASON'],
                   head=effective.get('HEAD', ''), revision=revision, contract=contract,
                   outcome=effective.get('OUTCOME', 'UNRESOLVED'))
    encoded = json.dumps(payload, separators=(',', ':'), ensure_ascii=True)
    if len(encoded.encode('ascii')) >= 1024:
        raise ValueError('Display observation exceeds packet capacity')
    return encoded
