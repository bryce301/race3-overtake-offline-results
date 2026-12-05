#!/usr/bin/env python3
"""Per-corner report for empty-track runs (sideslip in every corner, user 2026-12-05), laps 2 and later of
runs/L_<TAG>_empty_s*.poses: mean time through each corner window (s on the v5 line), largest |sideslip| there, largest
distance off the run's own line, share of time at full steering lock; lap time, wall contacts, spins (|sideslip| > 60 deg or heading > 90 deg off the line).
A second table gives each corner's time minus the first TAG's.
usage: L_corner_report.py TAG [TAG ...]
"""
import re, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
S = Path(__file__).resolve().parent
WP = Path('/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints')
C = [('弯1–2', 13, 24.5), ('弯3', 24.5, 30.5), ('弯4', 30.5, 36), ('弯5', 36, 42.5), ('弯6', 42.5, 47.9), ('弯7', 47.9, 51), ('弯8', 51, 56), ('直道', 56, 13)]


def line(p):
    a = np.genfromtxt(p, delimiter=',', names=True); xy = np.c_[a['x'], a['y']]
    return xy, a['yaw'], np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))], cKDTree(xy)


V5 = line(WP / 'race3_fast_cc_v5_trial.csv'); LAP = V5[2][-1] + np.hypot(*(V5[0][0] - V5[0][-1]))


def one(tag, seed):
    path = re.search(r'^raceline_path:\s*"?([^"\s#]+)', (S / 'L_cfg' / f'{tag}_s{seed}' / 'mppi.yaml').read_text(), re.M)[1]
    own = line(path)
    P = np.loadtxt(S / 'runs' / f'L_{tag}_empty_s{seed}.poses')
    t, xy, yaw, slip, steer = P[:, 0], P[:, 1:3], P[:, 3], P[:, 16], P[:, 15]
    s = V5[2][V5[3].query(xy)[1]]
    d, i = own[3].query(xy)
    head = np.degrees(np.abs(np.angle(np.exp(1j * (yaw - own[1][i])))))
    log = (S / 'runs' / f'L_{tag}_empty_s{seed}.log').read_text()
    laps = [float(x) for x in re.search(r'lap times \[s\]:([\d. ]*)', log)[1].split()]
    wall = len(re.findall(r'^  WALL contact', log, re.M))
    wr = np.where((s[:-1] > LAP - 8) & (s[1:] < 8))[0]
    if not len(wr): return None
    k = slice(wr[0] + 1, None); t, s, d, slip, head, steer = t[k], s[k], d[k], slip[k], head[k], steer[k]
    spin = int(np.sum(np.diff(((np.abs(slip) > np.radians(60)) | (head > 90)).astype(int)) == 1))
    out = dict(lap=laps[1:], wall=wall, spin=spin)
    for n, a, b in C:
        times, j0 = [], None
        for j in range(1, len(s)):
            cross = lambda x: (s[j - 1] < x <= s[j] and s[j] - s[j - 1] < 2) or (x == 0)
            if s[j - 1] < a <= s[j] and s[j] - s[j - 1] < 2: j0 = j
            if j0 is not None and ((b > a and s[j - 1] < b <= s[j] and s[j] - s[j - 1] < 2) or (b < a and s[j - 1] < b <= s[j] and s[j] - s[j - 1] < 2)):
                times.append(t[j] - t[j0]); j0 = None
        m = (s >= a) & (s < b) if b > a else (s >= a) | (s < b)
        out[n] = (np.mean(times) if times else np.nan, np.degrees(np.abs(slip[m])).max(), d[m].max(), np.mean((steer[m] >= 0.30) | (steer[m] <= -0.40)))
    return out


res = {}
for tag in sys.argv[1:]:
    res[tag] = [r for sd in range(10) if (S / 'runs' / f'L_{tag}_empty_s{sd}.poses').exists() and (r := one(tag, sd))]
print('每格：平均用时 s / 最大侧偏° / 最大偏离 m / 方向打满的时间比例（+0.30 以上或 −0.40 rad 以下）\n')
print('| 变体 | 圈速 s | ' + ' | '.join(n for n, _, _ in C) + ' | 擦墙 | 甩尾 |'); print('|---|---:|' + '---|' * len(C) + '---:|---:|')
for tag, rs in res.items():
    if not rs: print(f'| {tag} | 不到 1 圈 |'); continue
    cells = [f'{np.nanmean([r[n][0] for r in rs]):.2f} / {max(r[n][1] for r in rs):.0f} / {max(r[n][2] for r in rs):.2f} / {np.mean([r[n][3] for r in rs]):.0%}' for n, _, _ in C]
    print(f'| {tag} | {np.mean([x for r in rs for x in r["lap"]]):.2f} | ' + ' | '.join(cells) + f' | {sum(r["wall"] for r in rs)} | {sum(r["spin"] for r in rs)} |')
ref = res[sys.argv[1]]
print(f'\n各弯用时和 {sys.argv[1]} 相比（s，负数是更快）\n')
print('| 变体 | 圈速 | ' + ' | '.join(n for n, _, _ in C) + ' |'); print('|---|---:|' + '---:|' * len(C))
for tag, rs in list(res.items())[1:]:
    if not rs: continue
    dl = np.mean([x for r in rs for x in r['lap']]) - np.mean([x for r in ref for x in r['lap']])
    print(f'| {tag} | {dl:+.2f} | ' + ' | '.join(f'{np.nanmean([r[n][0] for r in rs]) - np.nanmean([r[n][0] for r in ref]):+.2f}' for n, _, _ in C) + ' |')
