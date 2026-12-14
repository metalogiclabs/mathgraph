"""Consumer-side lease for recorded assurance; never rewrites historical CVT data."""
import math
import re
import time

VERDICTS = ('STATUS', 'HOMOGENEOUS', 'MIXED', 'FILTERED')
REQUIRED = (*VERDICTS, 'HEAD', 'REVISION', 'CONTRACT', 'REASON', 'OUTCOME',
            'POLL_SECONDS', 'RECEIVED_TIMESECONDS')
LEASE_SECONDS = 30


def _digest(value, lengths):
    return isinstance(value, str) and len(value) in lengths and re.fullmatch('[0-9a-f]+', value) is not None


def _unknown(reason):
    return {**dict.fromkeys(VERDICTS, 0), 'HEAD': '', 'REASON': reason, 'OUTCOME': 'UNRESOLVED'}


def _finite_number(value):
    return type(value) in (int, float) and 0 < value < 2**64 and math.isfinite(value)


def freshness_rows(rows, *, now=None, max_age=LEASE_SECONDS):
    """Validate one native get_tlm_packet RAW response and its receipt/poll times."""
    now = time.time() if now is None else now
    if not _finite_number(now) or type(max_age) is not int or not 0 < max_age <= LEASE_SECONDS:
        return None, 'INVALID_LEASE'
    if not isinstance(rows, list):
        return None, 'READ_UNAVAILABLE'
    values = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 3 or not isinstance(row[0], str):
            return None, 'MALFORMED_READBACK'
        key, value, limits = row
        if key not in REQUIRED:
            continue
        if key in values or (limits is not None and not isinstance(limits, str)):
            return None, 'MALFORMED_READBACK'
        if isinstance(limits, str) and limits.upper() == 'STALE':
            return None, 'PUBLISHER_STALE'
        values[key] = value
    if set(values) != set(REQUIRED):
        return None, 'MALFORMED_READBACK'
    for key in ('POLL_SECONDS', 'RECEIVED_TIMESECONDS'):
        stamp = values[key]
        if not _finite_number(stamp) or stamp > now + 2:
            return None, 'INVALID_TIME'
        if now - stamp > max_age:
            return None, 'PUBLISHER_STALE'
    return values, None


def effective_recorded(rows, revision, contract, *, now=None, max_age=LEASE_SECONDS):
    """Return only effective recorded verdicts, never a synthetic or expired PASS/FAIL."""
    values, reason = freshness_rows(rows, now=now, max_age=max_age)
    if reason:
        return _unknown(reason)
    if not _digest(revision, (40, 64)) or not _digest(contract, (64,)):
        return _unknown('PIN_REQUIRED')
    if values['REVISION'] != revision or values['CONTRACT'] != contract:
        return _unknown('IDENTITY_MISMATCH')
    if (values['REASON'] != 'RECORDED_NOT_LIVE' or not _digest(values['HEAD'], (64,))
            or values['OUTCOME'] not in ('UNRESOLVED', 'NOT_INDEPENDENTLY_ASSESSED')):
        return _unknown('NO_CURRENT_EVIDENCE')
    if any(type(values[key]) is not int or values[key] not in (0, 1, 2) for key in VERDICTS):
        return _unknown('INVALID_VERDICT')
    claims = [values[key] for key in VERDICTS[1:]]
    if values['STATUS'] != (0 if 0 in claims else 2 if 2 in claims else 1):
        return _unknown('AGGREGATE_MISMATCH')
    return {key: values[key] for key in (*VERDICTS, 'HEAD', 'REASON', 'OUTCOME')}
