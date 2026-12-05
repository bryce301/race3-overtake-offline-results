#!/usr/bin/env python3
"""race3 v5 line with a sideslip column for every corner (user, 2026-12-05 16:30): shape and speed of
race3_fast_cc_v5_trial.csv unchanged; sideslip = BETA deg, nose to the inside (negative in a left turn, as in make_line_v6.py),
full where the line turns tighter than R_FULL m, nothing above R_ZERO m, linear in curvature between, smoothed over 9 points.
ONLY: optional s ranges "a-b,c-d" outside which the sideslip is 0.
usage: L_make_slip_line.py NAME BETA_DEG [R_FULL=3] [R_ZERO=6] [ONLY]
"""
import sys
import numpy as np
W = '/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints'
name, beta = sys.argv[1], float(sys.argv[2])
rfull = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
rzero = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0
a = np.loadtxt(f'{W}/race3_fast_cc_v5_trial.csv', delimiter=',', skiprows=1)
xy, yaw = a[:, :2], a[:, 2]
ds = np.hypot(*(np.roll(xy, -1, 0) - xy).T); s = np.r_[0, np.cumsum(ds[:-1])]
c = np.angle(np.exp(1j * (np.roll(yaw, -1) - np.roll(yaw, 1)))) / (ds + np.roll(ds, 1))
c = np.convolve(np.r_[c[-2:], c, c[:2]], np.ones(5) / 5, 'valid')
w = np.clip((np.abs(c) - 1 / rzero) / (1 / rfull - 1 / rzero), 0, 1)
if len(sys.argv) > 5:
    keep = np.zeros(len(s), bool)
    for r in sys.argv[5].split(','):
        lo, hi = map(float, r.split('-')); keep |= (s >= lo) & (s <= hi)
    w *= keep
slip = -np.sign(c) * np.radians(beta) * w
slip = np.convolve(np.r_[slip[-4:], slip, slip[:4]], np.ones(9) / 9, 'valid')
np.savetxt(f'{W}/race3_fast_cc_v5_slip_{name}.csv', np.c_[a[:, :4], slip], delimiter=',', header='x,y,yaw,speed,sideslip', comments='', fmt='%.4f')
on = np.abs(slip) > np.radians(0.5)
edges = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
print(f'v5_slip_{name}: {beta} deg, full below R {rfull} m, none above {rzero} m; sideslip on s',
      ', '.join(f'{s[i]:.1f}-{s[min(j, len(s)) - 1]:.1f}' for i, j in zip(edges[::2], edges[1::2])))
