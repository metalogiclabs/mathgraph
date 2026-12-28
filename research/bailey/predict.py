"""Predict before reading any native labels or simulated beacon returns."""
import json
import sys
from pathlib import Path

import numpy as np

from verifier import NOISE, certify, envelope, forecast, geometry, residual


def pack(m):
    return (m[0,0], (m[1,0]+m[0,1])/2, m[1,1])


def predict(x, p, scan):
    params = []
    for j in range(3,len(x),2):
        y,h,g = geometry(x[:3],x[j:j+2])
        h,g = np.array(h),np.array(g)
        ab = h @ p[:3,:3] @ h.T + g @ p[j:j+2,j:j+2] @ g.T
        params.append((y,pack(ab),h,g,j))

    def disclose(i):
        _,_,h,g,j = params[i]
        d = h @ p[:3,j:j+2] @ g.T
        return pack(d+d.T)

    for z in scan:
        visible = [(residual(z,y),ab) for y,ab,*_ in params]
        out, opened = forecast(visible,disclose)
        zero = []
        for v,ab in visible:
            s = tuple(a+b for a,b in zip(NOISE,ab))
            zero.append(envelope(v,s,s))
        yield [out, opened, len(params), certify(zero)]


def run(stream):
    for header in stream:
        n,k = map(int,header.split())
        values = np.fromstring(next(stream),sep=' ')
        assert len(values)==n+n*n+2*k and np.isfinite(values).all()
        p = values[n:n+n*n].reshape((n,n),order='F')
        assert np.allclose(p,p.T,rtol=0,atol=1e-10)
        assert np.linalg.eigvalsh(p).min() >= -1e-10
        yield from predict(values[:n],p,values[-2*k:].reshape(k,2))


if __name__ == '__main__':
    with Path(sys.argv[1]).open() as stream:
        for row in run(stream):
            print(json.dumps(row))
