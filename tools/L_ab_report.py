#!/usr/bin/env python3
"""Car-run summary for A/B replay runs of one or more TAGs (L_results/<TAG>.json + runs/L_<TAG>_*.log):
passes, runs passed, car contacts split by where (hairpin s 40-57, straight s 58-64 / 0-14, elsewhere) and by who hit
(we_hit: it is ahead of us, + along the line), wall contacts, passed back, closest, brake, first-pass time
(seconds from the start until the true gap first turns negative), clean runs.
usage: L_ab_report.py TAG [TAG ...]
"""
import json, re, sys
from pathlib import Path
S = Path(__file__).resolve().parent


def zone(s):
    return 'hairpin' if 40 <= s < 57 else 'straight' if s >= 58 or s < 14 else 'other'


print('| 变体 | 运行 | 超过的运行 | 撞前车（发卡 / 直道 / 其他） | 被撞车尾 | 擦墙 | 被反超 | 最近 中位数 m | 急刹 | 第一次超过 中位数 s | 干净 | 空赛道圈速 s / 擦墙 / 误报 s |')
print('|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|')
for tag in sys.argv[1:]:
    d = json.load(open(S / 'L_results' / f'{tag}.json'))['runs']
    cars = {n: r for n, r in d.items() if r['car'] in ('A', 'B')}
    zones = {'hairpin': 0, 'straight': 0, 'other': 0}; ptimes = []
    for n in cars:
        t = (S / 'runs' / f'{n}.log').read_text()
        for s, along in re.findall(r'CAR contact .*?s ([\d.]+): .*?it is ([-+][\d.]+) m along', t):
            if float(along) > 0:
                zones[zone(float(s))] += 1
        m = re.search(r'^\s*([\d.]+) s  s .*?true gap\s+-', t, re.M)
        ptimes.append(float(m[1]) if m else float('inf'))
    rs = list(cars.values()); tot = lambda k: sum(r[k] for r in rs)
    clean = sum(r['passed'] > 0 and r['we_hit'] == 0 and r['wall_contacts'] == 0 and r['closest'] >= 0.15 and r['passed_back'] == 0 for r in rs)
    pt = sorted(ptimes); ptm = pt[len(pt) // 2]
    emp = [r for r in d.values() if r['car'] == 'empty']; el = [x for r in emp for x in r['laps'][1:]]
    es = f'{sum(el) / len(el):.2f} / {sum(r["wall_contacts"] for r in emp)} / {sum(r["not_car_s"] for r in emp):.1f}' if el else '—'
    print(f'| {tag} | {len(rs)} | {sum(r["passed"] > 0 for r in rs)} | {tot("we_hit")}（{zones["hairpin"]} / {zones["straight"]} / {zones["other"]}） | {tot("hit_us")} | '
          f'{tot("wall_contacts")} | {tot("passed_back")} | {sorted(r["closest"] for r in rs)[len(rs) // 2]:.2f} | {tot("brake")} | '
          f'{ptm:.1f}{"" if ptm < 1e9 else ""} | {clean} | {es} |')
