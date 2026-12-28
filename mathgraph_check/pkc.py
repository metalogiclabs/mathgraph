"""Minimum sign supplement for PKC real rotations, evaluated in binary64.

PKC record order is (scalar, vector1, vector2, vector3) in engineering
style. The requested signed output is SPICE (w, -x, -y, -z). Supply a
pure receiver on SPICE tuples, e.g. tuple for signed recovery. Its answers
must have Boolean equality. No receiver means rotation alone.

The flag is relative to the deterministic lift of the *stored* matrix.
Preserve that matrix unchanged. The guarantee sought is the same hemisphere
and numerical agreement, never original floating-point bit patterns.
"""
from dataclasses import dataclass
from math import fsum, hypot, isfinite, sqrt
from typing import Callable

Quaternion = tuple[float, float, float, float]
Matrix = tuple[float, ...]  # row-major


def _lift(m: Matrix) -> Quaternion:
    # Four candidates for 4*q_i^2. The largest avoids division near zero.
    a, b, c, d, e, f, g, h, i = m
    diag = (1+a+e+i, 1+a-e-i, 1-a+e-i, 1-a-e+i)
    k = max(range(4), key=diag.__getitem__)
    row = ((diag[0], h-f, c-g, d-b),
           (h-f, diag[1], b+d, c+g),
           (c-g, b+d, diag[2], f+h),
           (d-b, c+g, f+h, diag[3]))[k]
    scale = 2 * sqrt(diag[k])
    return tuple(v / scale for v in row)


@dataclass(frozen=True)
class Rotation:
    matrix: Matrix

    def representative(self) -> Quaternion:
        return _lift(self.matrix)


@dataclass(frozen=True)
class Record(Rotation):
    flip: bool = False

    def representative(self) -> Quaternion:
        q = _lift(self.matrix)
        return tuple(-v for v in q) if self.flip else q


def encode(engineering: Quaternion,
           receiver: Callable[[Quaternion], object] | None = None) -> Rotation:
    """Use a constant flag on unsplit pairs. Pass None for invariant uses.

    For a supplied receiver this tests only the actual antipodes. A global
    zero-bit decision needs an invariance proof or exhaustive finite domain.
    For exact finite answers use mathgraph_check.repair.Repair on pairs
    of stored matrix and desired answer, using bytes for bitwise recovery.
    """
    w, a, b, c = map(float, engineering)
    if not all(map(isfinite, (w, a, b, c))) or abs(hypot(w, a, b, c) - 1) > 2e-15:
        raise ValueError("expected a finite unit engineering quaternion")
    q = w, -a, -b, -c
    w, x, y, z = q
    m = (w*w+x*x-y*y-z*z, 2*(x*y-w*z), 2*(x*z+w*y),
         2*(x*y+w*z), w*w-x*x+y*y-z*z, 2*(y*z-w*x),
         2*(x*z-w*y), 2*(y*z+w*x), w*w-x*x-y*y+z*z)
    m = tuple(v if v else 0.0 for v in m)
    if receiver is None:
        return Rotation(m)
    if receiver(q) == receiver(tuple(-v for v in q)):
        return Record(m)
    dot = fsum(u*v for u, v in zip(q, _lift(m)))
    if abs(dot) < 0.99:
        raise ArithmeticError("ambiguous quaternion lift")
    return Record(m, dot < 0)
