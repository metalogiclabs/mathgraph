"""Apply experimental, bounded repair to exact source; fail on source drift."""
from pathlib import Path
import sys

p = Path(sys.argv[1])
s = p.read_text()
old = "    offset = xp.asarray((n1 + 1) / 2, dtype=ranks.dtype, device=xp_device(ranks))\n    U1 = xp.sum(ranks[..., :x.shape[-1]] - offset[..., xp.newaxis], axis=-1)"
new = "    if not is_marray(xp) and ranks.dtype == xp.float32 and n1 + n2 <= 2**20:\n        U1 = _mwu_u_float32_exact32(ranks[..., :x.shape[-1]], n1, n2, xp)\n    else:\n        offset = xp.asarray((n1 + 1) / 2, dtype=ranks.dtype, device=xp_device(ranks))\n        U1 = xp.sum(ranks[..., :x.shape[-1]] - offset[..., xp.newaxis], axis=-1)"
helper = "def _mwu_u_float32_exact32(ranks, n1, n2, xp):\n    \"\"\"Accumulate 2U exactly for n1 + n2 <= 2**20, then round to float32.\"\"\"\n    d = xp.astype(2 * ranks, xp.int32) - (n1 + 1)\n    if n1 * (2 * (n1 + n2) - n1 - 1) <= 2**31 - 1:\n        return xp.astype(xp.sum(d, axis=-1, dtype=xp.int32), ranks.dtype) * 0.5\n\n    # Split into base-1024 limbs. Both integer reductions fit int32.\n    base = 1024\n    hi = xp.sum(d // base, axis=-1, dtype=xp.int32)\n    lo = xp.sum(d % base, axis=-1, dtype=xp.int32)\n    hi = hi + lo // base\n    lo = lo % base\n\n    # Avoid double rounding when converting a high limb exactly halfway\n    # between adjacent float32s and the low limb pushes it above the midpoint.\n    fhi = xp.astype(hi, ranks.dtype)\n    next_hi = xp.nextafter(fhi, xp.full_like(fhi, xp.inf))\n    rounded = xp.astype(fhi, xp.int32)\n    spacing = xp.astype(next_hi, xp.int32) - rounded\n    bump = (lo != 0) & (hi > rounded) & (2 * (hi - rounded) == spacing)\n    fhi = xp.where(bump, next_hi, fhi)\n    return fhi * (base // 2) + xp.astype(lo, ranks.dtype) * 0.5\n\n\n"
assert s.count(old) == 1
assert s.count("def _get_mwu_z(") == 1
s = s.replace(old, new).replace("def _get_mwu_z(", helper + "def _get_mwu_z(")
p.write_text(s)
