#!/usr/bin/env python3
"""Hairpin report for empty-track runs (T5/T6 of requests/2026-12-05_T5-T6_hairpins.md), from runs/L_<TAG>_empty_s*.poses
(0.02 s rows: t x y yaw speed ... steer(15) sideslip(16)) and the .log, laps 2 and later only.
s comes from the v5 line (corner windows), the deviation from the run's own line (mppi.yaml raceline_path of its config).
Corners: 6 = s 43.5-47.5, 7 = 47.5-51.2, 8 = 51.2-55.5; hairpin section s 42-56; exit straight s 55-60.
Full lock: steer >= 0.30 or <= -0.40 rad (limits +0.31 / -0.41). Spin: |sideslip| > 60 deg or heading > 90 deg off the line.
usage: L_hairpin_report.py TAG [TAG ...]
"""
import json, re, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
S = Path(__file__).resolve().parent
WP = Path('/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints')


def line(p):
    a = np.genfromtxt(p, delimiter=',', names=True)
    xy = np.c_[a['x'], a['y']]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    return xy, a['yaw'], s, cKDTree(xy)


V5 = line(WP / 'race3_fast_cc_v5_trial.csv'); LAP = V5[2][-1] + np.hypot(*(V5[0][0] - V5[0][-1]))
CORN = {'6': (43.5, 47.5), '7': (47.5, 51.2), '8': (51.2, 55.5)}


def one(tag, seed):
    cfg = S / 'L_cfg' / f'{tag}_s{seed}' / 'mppi.yaml'
    path = re.search(r'^raceline_path:\s*"?([^"\s#]+)', cfg.read_text(), re.M)[1]
    own = line(path)
    P = np.loadtxt(S / 'runs' / f'L_{tag}_empty_s{seed}.poses')
    t, xy, yaw, v, steer, slip = P[:, 0], P[:, 1:3], P[:, 3], P[:, 4], P[:, 15], P[:, 16]
    s = V5[2][V5[3].query(xy)[1]]
    d, i = own[3].query(xy)
    nrm = np.c_[-np.sin(own[1][i]), np.cos(own[1][i])]
    e = np.einsum('ij,ij->i', xy - own[0][i], nrm)
    head = np.degrees(np.abs(np.angle(np.exp(1j * (yaw - own[1][i])))))
    log = (S / 'runs' / f'L_{tag}_empty_s{seed}.log').read_text()
    laps = [float(x) for x in (re.search(r'lap times \[s\]:([\d. ]*)', log)[1]).split()]
    wall = len(re.findall(r'^  WALL contact', log, re.M))
    wraps = np.where((s[:-1] > LAP - 8) & (s[1:] < 8))[0]
    if len(wraps) < 1:
        return None
    k = slice(wraps[0] + 1, None)          # after the first completed lap
    t, s, e, v, steer, slip, head = t[k], s[k], e[k], v[k], steer[k], slip[k], head[k]
    spin = int(np.sum(np.diff(((np.abs(slip) > np.radians(60)) | (head > 90)).astype(int)) == 1))
    seg = []                                 # time s 42 -> 56 per lap
    inside = False
    for j in range(1, len(s)):
        if s[j - 1] < 42 <= s[j] and s[j] - s[j - 1] < 2: t0 = t[j]; inside = True
        if inside and s[j - 1] < 56 <= s[j] and s[j] - s[j - 1] < 2: seg.append(t[j] - t0); inside = False
    out = dict(lap=laps[1:], seg=seg, wall=wall, spin=spin)
    for c, (a, b) in CORN.items():
        m = (s >= a) & (s < b)
        out[c] = (np.abs(e[m]).max(), v[m].min(), np.degrees(np.abs(slip[m])).max(), np.mean((steer[m] >= 0.30) | (steer[m] <= -0.40)))
    m = (s >= 55) & (s < 60)
    out['exit'] = (np.abs(e[m]).max(), np.degrees(np.abs(slip[m])).max(), np.sqrt(np.mean(e[m] ** 2)))
    return out


print('| 变体 | 圈速 s | s 42–56 用时 s | 弯 6：偏离 m / 最低 m/s / 侧偏° / 打满 | 弯 7 | 弯 8 | 出弯 s 55–60：偏离最大 / rms m / 侧偏° | 擦墙 | 甩尾 |')
print('|---|---:|---:|---|---|---|---|---:|---:|')
for tag in sys.argv[1:]:
    rs = [r for sd in (0, 1, 2) if (S / 'runs' / f'L_{tag}_empty_s{sd}.poses').exists() and (r := one(tag, sd))]
    if not rs: print(f'| {tag} | — |'); continue
    lap = [x for r in rs for x in r['lap']]; seg = [x for r in rs for x in r['seg']]
    cell = lambda c: '{:.2f} / {:.1f} / {:.0f} / {:.0%}'.format(max(r[c][0] for r in rs), min(r[c][1] for r in rs), max(r[c][2] for r in rs), np.mean([r[c][3] for r in rs]))
    ex = f'{max(r["exit"][0] for r in rs):.2f} / {np.mean([r["exit"][2] for r in rs]):.2f} / {max(r["exit"][1] for r in rs):.0f}'
    print(f'| {tag} | {np.mean(lap):.2f} | {np.mean(seg):.2f} | {cell("6")} | {cell("7")} | {cell("8")} | {ex} | {sum(r["wall"] for r in rs)} | {sum(r["spin"] for r in rs)} |')
