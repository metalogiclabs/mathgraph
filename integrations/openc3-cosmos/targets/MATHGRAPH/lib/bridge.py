"""Read-only projection of the existing MathGraph assurance API, not a verifier."""
import json
import os
import re
import time
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

CLAIMS = ('homogeneous', 'mixed', 'filtered')
CODES = {'UNKNOWN': 0, 'PASS': 1, 'FAIL': 2}
MAX_BYTES = 2_000_000


def digest(value, lengths=(64,)):
    return isinstance(value, str) and len(value) in lengths and re.fullmatch('[0-9a-f]+', value) is not None


def packet(states=None, *, head='', revision='', contract='', event_seconds=0,
           reason='NO_EVIDENCE', outcome='UNRESOLVED', now=None):
    states = states if states is not None else dict.fromkeys(CLAIMS, 'UNKNOWN')
    overall = 'UNKNOWN' if 'UNKNOWN' in states.values() else 'FAIL' if 'FAIL' in states.values() else 'PASS'
    return {'STATUS': CODES[overall], **{key.upper(): CODES[states[key]] for key in CLAIMS},
            'HEAD': head, 'REVISION': revision, 'CONTRACT': contract,
            'EVENT_SECONDS': event_seconds, 'POLL_SECONDS': int(time.time() if now is None else now),
            'REASON': reason, 'OUTCOME': outcome}


def project(snapshot, project_id, branch, revision, contract, *, now=None):
    """Require exact source and adopted contract; never promote missing evidence."""
    safe_revision = revision if digest(revision, (40, 64)) else ''
    safe_contract = contract if digest(contract) else ''
    def unknown(reason):
        return packet(revision=safe_revision, contract=safe_contract, reason=reason, now=now)
    if not safe_revision or not safe_contract:
        return unknown('PIN_REQUIRED')
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get('event'), dict):
        return unknown('NO_EVIDENCE')
    event = snapshot['event']
    source = event.get('source')
    head = snapshot.get('head')
    if not digest(head) or event.get('id') != head or event.get('project') != project_id or event.get('branch') != branch:
        return unknown('IDENTITY_MISMATCH')
    if not isinstance(source, dict) or source.get('commit') != revision or source.get('dirty') is not False:
        return unknown('REVISION_MISMATCH')
    if event.get('contract_version') != contract:
        return unknown('CONTRACT_MISMATCH')
    at = event.get('at_ns')
    if type(at) is not int or not 0 < at < 2**64 or at // 1_000_000_000 > int(time.time() if now is None else now) + 60:
        return unknown('INVALID_EVENT_TIME')
    claims = snapshot.get('claims')
    if not isinstance(claims, dict) or set(claims) != set(CLAIMS):
        return unknown('CLAIM_SET_MISMATCH')
    states = {}
    for key in CLAIMS:
        row = claims[key]
        status = row.get('status') if isinstance(row, dict) else None
        if not isinstance(status, str) or status not in CODES:
            return unknown('INVALID_VERDICT')
        states[key] = status
    outcome = snapshot.get('outcome_status')
    if outcome not in ('UNRESOLVED', 'NOT_INDEPENDENTLY_ASSESSED'):
        return unknown('INVALID_OUTCOME')
    data = packet(states, head=head, revision=revision, contract=contract,
                  event_seconds=at // 1_000_000_000, reason='RECORDED_NOT_LIVE', outcome=outcome, now=now)
    if snapshot.get('status') != next(key for key, code in CODES.items() if code == data['STATUS']):
        return unknown('AGGREGATE_MISMATCH')
    return data


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_snapshot(origin, project_id, branch, revision, token):
    url = urlsplit(origin)
    if (url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password
            or url.query or url.fragment or url.path not in ('', '/')):
        raise ValueError('invalid origin')
    if url.scheme == 'http' and url.hostname not in ('localhost', '127.0.0.1', '::1'):
        raise ValueError('HTTPS required')
    if not re.fullmatch('[A-Za-z0-9_-]{1,80}', project_id) or not re.fullmatch('[A-Za-z0-9_-]{1,80}', branch):
        raise ValueError('invalid project or branch')
    if not digest(revision, (40, 64)) or not token:
        raise ValueError('missing pin or read token')
    path = '/api/v1/projects/' + quote(project_id, safe='') + '/branches/' + quote(branch, safe='')
    req = Request(origin.rstrip('/') + path + '?' + urlencode({'revision': revision}),
                  headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'}, method='GET')
    with build_opener(NoRedirects).open(req, timeout=10) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('response too large')
    return json.loads(data)


def read_token(env):
    """Resolve an operator-provisioned file on every poll; never log its contents."""
    token = env.get('MATHGRAPH_READ_TOKEN', '')
    path = env.get('MATHGRAPH_READ_TOKEN_FILE', '')
    if path:
        if token:
            raise ValueError('ambiguous credential source')
        with open(path, 'rb') as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError('invalid credential')
        if raw.endswith(b'\r\n'):
            raw = raw[:-2]
        elif raw.endswith(b'\n'):
            raw = raw[:-1]
        token = raw.decode('ascii')
        if not re.fullmatch(r'[A-Za-z0-9._~+/-]+=*', token):
            raise ValueError('invalid credential')
    return token


def poll(env=None, reader=read_snapshot):
    env = os.environ if env is None else env
    origin, project_id, branch, revision, contract = (
        env.get('MATHGRAPH_' + key, '') for key in ('URL', 'PROJECT', 'BRANCH', 'REVISION', 'CONTRACT'))
    if not digest(revision, (40, 64)) or not digest(contract):
        return packet(reason='PIN_REQUIRED')
    try:
        return project(reader(origin, project_id, branch, revision, read_token(env)), project_id, branch, revision, contract)
    except Exception:
        # Do not print credentials, response bodies or URLs. Never retain a prior PASS on failed polling.
        return packet(revision=revision, contract=contract, reason='READ_UNAVAILABLE')


def demo():
    """Synthetic frame-label examples: numeric values remain unchanged and in range."""
    vectors = ((7000, 0, 0), (0, 7, 0))
    if not all(abs(x) <= 8000 for vector in vectors for x in vector):
        raise ValueError('demo control must remain in range')
    def observe(filtered_frame, mixed_rejected, available=True):
        return {'homogeneous': 'PASS', 'mixed': 'PASS' if mixed_rejected else 'FAIL',
                'filtered': ('PASS' if filtered_frame == 'ITRF93' else 'FAIL') if available else 'UNKNOWN'}
    for label, states in (
        ('SYNTHETIC_BASELINE', observe('ITRF93', True)),
        ('SYNTHETIC_WRONG_FRAME', observe('EME2000', False)),
        ('SYNTHETIC_RESTORED', observe('ITRF93', True)),
        ('SYNTHETIC_WITHDRAWAL', observe('ITRF93', True, False)),
        ('SYNTHETIC_FRESH', observe('ITRF93', True)),
    ):
        yield packet(states, reason=label)
