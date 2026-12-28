"""Check reference consistency independently of the EKF. No estimate is fed back."""
import sys
from pathlib import Path
import numpy as np


def audit(root, robot):
    def read(name):
        a = np.loadtxt(root / (name + '.dat'))
        return a[np.argsort(a[:, 0], kind='stable')]

    codes = {code: subject for subject, code in read('Barcodes')}
    assert len(codes) == 5 + len(read('Landmark_Groundtruth'))
    landmarks = {row[0]: row[1:3] for row in read('Landmark_Groundtruth')}
    p = 'Robot' + str(robot) + '_'
    t, x, y, h = read(p+'Groundtruth').T
    h = np.unwrap(h)
    rows = read(p+'Measurement')
    rows = np.array([r for r in rows if codes.get(r[1]) in landmarks])
    times, ids, radius, angle = rows.T
    target = np.array([landmarks[codes[j]] for j in ids])
    u, v, w = read(p+'Odometry').T
    mid = (times[0]+times[-1])/2

    def pose(q):
        ix = np.searchsorted(t, q).clip(1, len(t)-1)
        ok = (q >= t[0]) & (q <= t[-1]) & (t[ix]-t[ix-1] <= .25)
        return ok, *(np.interp(q, t, col) for col in (x,y,h))

    def distance(sel, delay):
        ok, a, b, heading = pose(times[sel]+delay)
        direction = heading + angle[sel]
        return np.where(ok,np.hypot(a+radius[sel]*np.cos(direction)-target[sel,0],
                                    b+radius[sel]*np.sin(direction)-target[sel,1]),np.nan)

    # Choose a diagnostic shift only on the first half. Assess on the second.
    train = np.flatnonzero(times < mid)[::5]
    test = np.flatnonzero(times >= mid)
    def cost(s):
        d = distance(train, s)
        return np.nanmedian(d) if np.isfinite(d).sum() >= .6*len(d) else np.inf
    coarse = min(range(-60,61),key=cost)
    dt = min(np.arange(coarse-1,coarse+1.01,.05),key=cost)
    a,b = distance(test,0),distance(test,dt)
    ok = np.isfinite(a) & np.isfinite(b)
    assert ok.sum()>50
    # One-second integrated turn commands versus changes in Vicon heading.
    ticks=np.arange(max(u[0],mid),min(u[-1],t[-1])-1,1.)
    yaw=np.r_[0,np.cumsum(np.diff(u)*w[:-1])]
    cmd=np.interp(ticks+1,u,yaw)-np.interp(ticks,u,yaw)
    def turn(s):
        valid,_,_,h0=pose(ticks+s)
        end,_,_,h1=pose(ticks+s+1)
        return np.where(valid & end,np.abs(np.angle(np.exp(1j*(cmd-h1+h0)))),np.nan)
    z0,z1=turn(0),turn(dt)
    ok1,_,_,h0=pose(ticks)
    ok2,_,_,h1=pose(ticks+1)
    active=ok1 & ok2 & (np.abs(cmd)>.1)
    gain=np.median(np.angle(np.exp(1j*(h1-h0)))[active]/cmd[active])
    both=np.isfinite(z0)&np.isfinite(z1)
    print('REF',root.name[-1],robot,round(dt,3),ok.sum(),
          *(round(float(j),5) for j in (np.median(a[ok]),np.median(b[ok]),
                                        np.mean(z0[both]),np.mean(z1[both]),gain)))


if __name__=='__main__':
    for d in range(1,10):
        for j in range(1,6):
            audit(Path(sys.argv[1])/f'MRCLAM_Dataset{d}',j)
