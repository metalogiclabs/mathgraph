"""V4 follow-up: fail-closed value-level screening and independent witness replay.

No implementation repair is authorized by this module. A representation-equivalence
finding is conditional on the explicitly supplied value-only contract. The geodesic
oracle is witness-specific, not a global shortest-path proof or inferred tolerance.
"""
import ast
import hashlib
import json
import math
import re
import sys
import zipfile
from pathlib import Path


def parse_value(text, *, unordered_mapping=False, numpy_scalar_repr=False):
    """Limited repr grammar; no eval, imports, arbitrary calls or blanket tolerance."""
    if len(text) > 20000:
        raise ValueError('input too large')
    root = ast.parse(text.strip(), mode='eval')
    if sum(1 for _ in ast.walk(root)) > 2000:
        raise ValueError('too many AST nodes')

    def value(n):
        if isinstance(n, ast.Constant) and type(n.value) in (bool, int, float, str, type(None)):
            v = n.value
            if type(v) is float:
                if not math.isfinite(v):
                    raise ValueError('nonfinite')
                return ('float', v.hex())
            return (type(v).__name__, v)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            if isinstance(n.operand, ast.Constant) and type(n.operand.value) in (int, float):
                return value(ast.Constant(ast.literal_eval(n)))
            raise ValueError('unsupported unary expression')
        if isinstance(n, (ast.Tuple, ast.List)):
            return (type(n).__name__, tuple(value(x) for x in n.elts))
        if isinstance(n, ast.Dict) and unordered_mapping:
            if any(not isinstance(k, ast.Constant) or type(k.value) is not str for k in n.keys):
                raise ValueError('unsupported mapping key')
            keys = [k.value for k in n.keys]
            if len(keys) != len(set(keys)):
                raise ValueError('duplicate mapping key')
            return ('dict', tuple(sorted((k, value(v)) for k, v in zip(keys, n.values))))
        if numpy_scalar_repr:
            def numpy_attr(x):
                return x.attr if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name) and x.value.id in ('np', 'numpy') else None
            attr = numpy_attr(n)
            if attr in ('True_', 'False_'):
                return ('bool', attr == 'True_')
            if isinstance(n, ast.Call) and numpy_attr(n.func) == 'float64' and len(n.args) == 1 and not n.keywords:
                v = value(n.args[0])
                if v[0] == 'float':
                    return v
        raise ValueError('unsupported representation')

    return value(root.body)


def screen(want, got, *, value_only=False, unordered_mapping=False, numpy_scalar_repr=False):
    """Non-authorizing admission gate. Unknowns never authorize source changes."""
    if not value_only:
        return 'UNKNOWN_CONTRACT'
    try:
        flags = dict(unordered_mapping=unordered_mapping, numpy_scalar_repr=numpy_scalar_repr)
        a, b = parse_value(want, **flags), parse_value(got, **flags)
    except (ValueError, SyntaxError, RecursionError, TypeError, OverflowError):
        return 'UNKNOWN_REPRESENTATION'
    return 'VALUE_EQUIVALENT' if a == b else 'UNKNOWN_NEEDS_ORACLE'


def archive_rows(path, digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        groups = {g['id']: g for g in json.loads(z.read('frozen-groups.json'))}
        rows = json.loads(z.read('natural-baseline.json'))
        failures = []
        for r in rows:
            if r['status'] != 'FAIL':
                continue
            pairs = re.findall(r'(?ms)^Expected:\n(.*?)^Got:\n(.*?)(?=^\*{6,}|\Z)', r['detail'])
            assert len(pairs) == r['failed']
            for want, got in pairs:
                failures.append(dict(group=r['id'], source=groups[r['id']]['path'], want=want.strip(), got=got.strip()))
        return dict(members=len(z.namelist()), failures=failures, protected=json.loads(z.read('protected-original.json')))


def geodesic_oracle(dps, binary_input=True):
    """Independent quadrature on the WGS84 ellipsoid's auxiliary sphere."""
    import mpmath as m
    with m.workdps(dps):
        a = m.mpf(6378137)
        f = 1 / m.mpf('298.257223563')
        b = a * (1 - f)
        ep2 = (a*a - b*b)/(b*b)
        raw = ('-41.32', '174.81', '40.96', '-5.50')
        lat1, lon1, lat2, lon2 = [m.mpf(float(x) if binary_input else x) for x in raw]
        beta1, beta2 = [m.atan((1-f)*m.tan(m.radians(x))) for x in (lat1, lat2)]
        target = m.radians((lon2-lon1) % 360)

        def auxiliary(az):
            sa = m.sin(az)*m.cos(beta1)
            ca = m.sqrt(1-sa*sa)
            sig1 = m.atan2(m.sin(beta1), m.cos(beta1)*m.cos(az))
            sig2 = m.asin(m.sin(beta2)/ca)
            k2 = ep2*ca*ca
            def q(s): return m.sqrt(1+k2*m.sin(s)**2)
            def dl(s): return (1-f)*sa*q(s)/(1-ca*ca*m.sin(s)**2)
            pts = [sig1, -m.pi/2, 0, sig2]
            return m.quad(dl, pts), b*m.quad(q, pts), m.atan2(sa, ca*m.cos(sig2)), sig2-sig1

        az = m.findroot(lambda z: auxiliary(z)[0]-target, (m.radians(160), m.radians(162)))
        lon, dist, azi2, arc = auxiliary(az)
        return dict(azi1=m.nstr(m.degrees(az), 40), azi2=m.nstr(m.degrees(azi2), 40), s12=m.nstr(dist, 40), a12=m.nstr(m.degrees(arc), 40), longitude_residual=m.nstr(abs(lon-target), 8))


def controls():
    # These are authored calibration controls, not natural discoveries.
    cases = [
        ('mapping_order', "{'a': 1, 'b': 2}", "{'b': 2, 'a': 1}", True, True, False, 'VALUE_EQUIVALENT'),
        ('nested_scalar', '(4.0, 4.0)', '(np.float64(4.0), np.float64(4.0))', True, False, True, 'VALUE_EQUIVALENT'),
        ('boolean_true', 'True', 'np.True_', True, False, True, 'VALUE_EQUIVALENT'),
        ('boolean_false', 'False', 'np.False_', True, False, True, 'VALUE_EQUIVALENT'),
        ('changed_number', "{'a': 1.0}", "{'a': 1.0000000000001}", True, True, False, 'UNKNOWN_NEEDS_ORACLE'),
        ('missing_key', "{'a': 1}", '{}', True, True, False, 'UNKNOWN_NEEDS_ORACLE'),
        ('changed_wrapper_value', '4.0', 'np.float64(5.0)', True, False, True, 'UNKNOWN_NEEDS_ORACLE'),
        ('type_obligation_unsupplied', 'True', 'np.True_', False, False, True, 'UNKNOWN_CONTRACT'),
        ('mapping_order_observable', "{'a': 1, 'b': 2}", "{'b': 2, 'a': 1}", True, False, False, 'UNKNOWN_REPRESENTATION'),
        ('bool_int_distinct', 'True', '1', True, False, False, 'UNKNOWN_NEEDS_ORACLE'),
        ('signed_zero', '0.0', '-0.0', True, False, False, 'UNKNOWN_NEEDS_ORACLE'),
        ('shape_type', '(1,)', '[1]', True, False, False, 'UNKNOWN_NEEDS_ORACLE'),
        ('arbitrary_call', '4.0', 'other.float64(4.0)', True, False, True, 'UNKNOWN_REPRESENTATION'),
        ('unsupported_dtype', '4.0', 'np.float32(4.0)', True, False, True, 'UNKNOWN_REPRESENTATION'),
        ('nonfinite', '1.0', '1e999', True, False, False, 'UNKNOWN_REPRESENTATION'),
        ('duplicate_key', "{'a': 2}", "{'a': 1, 'a': 2}", True, True, False, 'UNKNOWN_REPRESENTATION'),
        ('integer_float_distinct', '1', '1.0', True, False, False, 'UNKNOWN_NEEDS_ORACLE'),
    ]
    report = []
    for name, want, got, contract, mapping, numpy, expected in cases:
        actual = screen(want, got, value_only=contract, unordered_mapping=mapping, numpy_scalar_repr=numpy)
        assert actual == expected, (name, actual, expected)
        report.append(dict(name=name, expected=expected, actual=actual))
    return report


def main(geo_zip, transform_zip):
    import geographiclib.geodesic as geod
    import mpmath as m
    import numpy as np
    geo = archive_rows(geo_zip, 'c9b01503bbcf53bd806cf939679e26a91d28ced17a7ff09ff9ebdd4c6f3c378d')
    tr = archive_rows(transform_zip, '69b0a9722588ec10c2698dc590f478f0f725e0e7876374122a4d58bda2c5a21c')
    pinned = {'geodesic.py':'85f03197e1349160de4bbfa308c763867886efb6','geomath.py':'33767671998ccd1d4c1f74f61e80101828b7fef8','constants.py':'35d053c4e6b5fdbe9bc5fdf026939cf033e8b38e','geodesiccapability.py':'6fa17bb0cf96e79fd419007b8dd20bf131e9dfd9'}
    for name, sha in pinned.items():
        b = (Path(geod.__file__).parent/name).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest() == sha
    r = geo['failures'][0]
    actual = geod.Geodesic.WGS84.Inverse(-41.32,174.81,40.96,-5.50)
    expected = ast.literal_eval(r['want'])
    assert repr(actual) == r['got']
    assert screen(r['want'],r['got'],value_only=True,unordered_mapping=True) == 'UNKNOWN_NEEDS_ORACLE'
    lo, hi = geodesic_oracle(45), geodesic_oracle(70)
    decimal = geodesic_oracle(70,False)
    errors = {}
    with m.workdps(70):
        for k in ('azi1','azi2','s12','a12'):
            ref = m.mpf(hi[k]); assert abs(ref-m.mpf(lo[k])) < m.mpf('1e-30')
            errors[k] = dict(actual=m.nstr(abs(m.mpf(actual[k])-ref),14),documented=m.nstr(abs(m.mpf(expected[k])-ref),14))
        assert all(m.mpf(errors[k]['actual']) < m.mpf(errors[k]['documented']) for k in ('azi1','azi2'))
        assert m.mpf(errors['s12']['actual']) < m.mpf('15e-9')
    for r in tr['failures']:
        r['screen'] = screen(r['want'],r['got'],value_only=True,numpy_scalar_repr=True)
        assert r['screen'] == 'VALUE_EQUIVALENT'
    # Function-level replay of the pinned transforms3d source expressions, not full checkout.
    I = np.identity(4)
    assert np.array_equal(I, np.diag([1,1,1,1]))
    assert (float(np.sum(I)),float(np.trace(I))) == (4.0,4.0)
    for seed in range(32):
        np.random.seed(seed)
        v = np.random.random(10000); v0 = np.random.random(10); v1 = np.random.random(10)
        assert all(0 <= float(x) < 1 for x in v)
        assert not any(float(x) == float(y) for x,y in zip(v0,v1))
    return dict(geographiclib=dict(archive=geo,verified_inverse_source_blobs=pinned,actual=actual,documented=expected,oracle_45=lo,oracle_70=hi,oracle_decimal_input=decimal,errors=errors,disposition='REJECT_IMPLEMENTATION_REPAIR_FOR_THIS_WITNESS'),transforms3d=dict(archive=tr,local_numpy=np.__version__,identity_replay=True,random_seed_controls=32,disposition='REJECT_IMPLEMENTATION_REPAIR_FOR_RETAINED_REPR_MISMATCHES'),controls=controls(),boundary='Retrospective evidence adjudication; explicit value contracts selected by investigator. No autonomous oracle selection, no held-out discovery claim, no global shortest-path proof or universal tolerance, no upstream edit.')


if __name__ == '__main__':
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),indent=2,sort_keys=True))
