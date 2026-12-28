"""Audit a range-bearing EKF gate from pre-association evidence only."""
from dataclasses import dataclass
from math import atan2, pi, hypot, log, isfinite

# Match is a one-based feature ID. -1 creates a feature and 0 drops the return.
# Intervals within EPS of a comparison are deliberately left unresolved.
EPS = 1e-8
NOISE = (.01, 0., (pi / 180) ** 2)


@dataclass(frozen=True)
class Bounds:
    low: float
    high: float
    score_low: float
    score_high: float


def measure(v, s):
    a, b, c = s
    det = a*c - b*b
    if a <= 0 or det <= 0 or not isfinite(det):
        raise ValueError('invalid innovation covariance')
    x, y = v
    n = (c*x*x - 2*b*x*y + a*y*y)/det
    if not isfinite(n) or n < -EPS:
        raise ValueError('invalid innovation')
    return n, log(det)


def envelope(v, lower, upper):
    hi, ldlo = measure(v, lower)
    lo, ldhi = measure(v, upper)
    return Bounds(lo, hi, lo+ldlo, hi+ldhi)


def certify(rows):
    """Return a forced verdict, or None if the intervals do not settle it."""
    if all(r.low > 25+EPS for r in rows):
        return -1
    if all(r.low > 4+EPS for r in rows) and any(r.high < 25-EPS for r in rows):
        return 0
    for i, r in enumerate(rows):
        if r.high < 4-EPS and all(
            j == i or s.low > 4+EPS or r.score_high+EPS < s.score_low
            for j, s in enumerate(rows)
        ):
            return i+1
    return None


def forecast(visible, read):
    """R + 2(A+B) dominates S since the covariance of a difference is PSD.
    A and B are the two projected marginal contributions. The callback is
    the only interface to a hidden symmetric cross term (three scalars).
    """
    bounds = [envelope(v, NOISE, tuple(r+2*a for r,a in zip(NOISE,ab)))
              for v,ab in visible]
    first = certify(bounds)
    opened = []
    if first is not None:
        return first, opened
    for i in sorted(range(len(bounds)), key=lambda j: bounds[j].low):
        v, ab = visible[i]
        s = tuple(r+a+c for r,a,c in zip(NOISE,ab,read(i)))
        bounds[i] = envelope(v,s,s)
        opened.append(i)
        out = certify(bounds)
        if out is not None:
            return out, opened
    return None, opened


def geometry(robot, feature):
    x,y,h = robot
    dx,dy = feature[0]-x, feature[1]-y
    d = hypot(dx,dy)
    u,w = dx/d, dy/d
    return (d,atan2(dy,dx)-h), [[-u,-w,0],[w/d,-u/d,-1]], [[u,w],[-w/d,u/d]]


def residual(z, expected):
    return z[0]-expected[0], (z[1]-expected[1]+pi)%(2*pi)-pi


def range_veto(stored, current, error):
    """Disjoint closed intervals imply that no common true range is possible."""
    if error < 0 or not all(map(isfinite,(stored,current,error))):
        raise ValueError('invalid evidence')
    return abs(stored-current) > 2*error+EPS
