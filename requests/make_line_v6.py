#!/usr/bin/env python3
"""Trial lines race3_fast_cc_v6_*.csv for the three hairpins (corners 6-8, s 41.5 .. 56) from race3_fast_cc_v5_trial.csv:
v5 turns there on 0.6-0.7 m, the car cannot turn tighter than about 1.05 m and runs 0.3-0.45 m wide (2026-12-05).
Each point moves across the v5 line to the curve of least bending that keeps CLEAR m from the map walls, mixed with v5 by MIX
(1 = all new); speed from LAT m/s2 sideways, 3.5 braking, 3 speeding up, never above v5's speed outside the corners.
BETA > 0 adds a sideslip column: that many degrees, nose to the inside, where the line turns tighter than 2 m.
usage: make_line_v6.py NAME [CLEAR=0.40] [MIX=1] [LAT=4.5] [BETA=0]"""
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree

from bag_common import F, WALL

name = sys.argv[1]
clear, mix, lat, beta = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((2, 0.40), (3, 1.0), (4, 4.5), (5, 0.0)))
W = f'{F}/f1tenth_mppi_overtake_cc_test/waypoints'
old = np.loadtxt(f'{W}/race3_fast_cc_v5_trial.csv', delimiter=',', skiprows=1)
a, b = 400, 590
q0 = old[a:b + 1, :2]
n = len(q0)
tree = cKDTree(WALL)
normal = np.c_[-np.sin(old[a:b + 1, 2]), np.cos(old[a:b + 1, 2])]   # to the left of v5
room = np.zeros((n, 2))                                          # how far each point may move right / left
for side, sign in ((0, -1.0), (1, 1.0)):
    for step in np.arange(0.02, 1.5, 0.02):
        free = (tree.query(q0 + sign * step * normal)[0] >= clear) & (room[:, side] > step - 0.03)
        room[free, side] = step
room[:4] = room[-4:] = 1e-4                                      # both ends stay, with their directions
def bending(d):   # the largest curvature (as a high power mean) plus a little of the mean, to stay smooth
    p = q0 + d[:, None] * normal
    v1, v2 = p[1:-1] - p[:-2], p[2:] - p[1:-1]
    k = 2 * (v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]) / (np.hypot(*v1.T) * np.hypot(*v2.T) * np.hypot(*(v1 + v2).T))
    return np.mean(k**8) ** 0.125 + 0.05 * np.mean(k**2) ** 0.5 + 20 * np.mean(np.diff(k)**2) ** 0.5
d = np.zeros(n) if mix == 0 else minimize(bending, np.zeros(n), method='L-BFGS-B', bounds=list(zip(-room[:, 0] - 1e-4, room[:, 1] + 1e-4)),
             options={'maxiter': 3000, 'maxfun': 2000000}).x
q = q0 + d[:, None] * normal
q = mix * q + (1 - mix) * q0
along = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
m = round(along[-1] / 0.1)
part = np.c_[[np.interp(np.linspace(0, along[-1], m + 1), along, q[:, i]) for i in (0, 1)]].T
xy = np.r_[old[:a, :2], part, old[b + 1:, :2]]
ahead, behind = np.roll(xy, -1, axis=0), np.roll(xy, 1, axis=0)
yaw = np.arctan2(*(ahead - behind).T[::-1])
ds = np.hypot(*(ahead - xy).T)
curv = np.angle(np.exp(1j * (np.roll(yaw, -1) - np.roll(yaw, 1)))) / (ds + np.roll(ds, 1))
curv = np.convolve(np.r_[curv[-2:], curv, curv[:2]], np.ones(5) / 5, 'valid')
s = np.r_[0, np.cumsum(ds[:-1])]
inside = np.arange(len(xy)) >= a
inside &= np.arange(len(xy)) <= a + m
speed = old[cKDTree(old[:, :2]).query(xy)[1], 3]
speed[inside] = np.minimum(8.0, np.sqrt(lat / np.maximum(abs(curv[inside]), 1e-3)))
speed[a + m - 15:] = np.minimum(speed[a + m - 15:], old[cKDTree(old[:, :2]).query(xy[a + m - 15:])[1], 3])   # v5's gentle exit
N = len(xy)
for _ in range(2):
    for i in range(N - 1, -1, -1):
        speed[i] = min(speed[i], (speed[(i + 1) % N]**2 + 2 * 3.5 * ds[i]) ** 0.5)
    for i in range(a, a + m + 1):
        speed[i + 1] = min(speed[i + 1], (speed[i]**2 + 2 * 3.0 * ds[i]) ** 0.5)
cols, head = [xy, yaw, speed], 'x,y,yaw,speed'
if beta > 0:
    slip = -np.sign(curv) * np.radians(beta) * np.clip((abs(curv) - 0.5) / 0.3, 0, 1) * inside
    cols.append(np.convolve(np.r_[slip[-4:], slip, slip[:4]], np.ones(9) / 9, 'valid'))
    head += ',sideslip'
np.savetxt(f'{W}/race3_fast_cc_v6_{name}.csv', np.column_stack(cols), delimiter=',', header=head, comments='', fmt='%.4f')
t_old = np.sum(np.hypot(*np.diff(old[a:b + 2, :2], axis=0).T) / old[a:b + 1, 3])
t_new = np.sum(ds[a:a + m + 1] / speed[a:a + m + 1])
print(f'v6_{name}: clear {clear} mix {mix} lat {lat} beta {beta}: tightest radius {1 / abs(curv[inside]).max():.2f} m, wall closest '
      f'{tree.query(part)[0].min():.2f} m (v5 {tree.query(q0)[0].min():.2f}), off v5 up to {np.hypot(*(q - q0).T).max():.2f} m, stretch '
      f'{along[-1]:.1f} m (v5 {0.1 * (b - a):.1f}), line time {t_old:.2f} -> {t_new:.2f} s, slowest {speed[inside].min():.1f} m/s, {N} points')
