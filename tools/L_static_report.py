#!/usr/bin/env python3
"""Per-position table for standing-object runs (T1 of requests/2026-12-05_T1-T4.md): for every TAG and every job of
the list, over the seeds: car contacts, closest distance to the object, emergency-brake steps, seconds below 0.3 m/s
(after the start), laps in the run; plus the empty-track lap times and wall contacts. Pass check: no contact at any
position, closest >= 0.25 m, not stuck (no run with more than 2 s below 0.3 m/s), no wall contact on the empty track.
The request's "empty track at most 0.1 s/lap slower" is not applied (user, 2026-12-05 15:45); lap times are reported.

usage: L_static_report.py JOBS.txt PREFIX TAG [TAG ...]      (PREFIX: job-name filter, e.g. p_)
"""
import json, re, sys
from pathlib import Path

S = Path(__file__).resolve().parent
jobs_file, prefix, tags = sys.argv[1], sys.argv[2], sys.argv[3:]
names = [l.split()[0] for l in open(S / jobs_file) if l.split() and l.split()[0].startswith(prefix)]


def laps_of(log):
    m = re.search(r'^laps ([\d.]+)', log.read_text(), re.M)
    return float(m[1]) if m else float('nan')


def stuck_of(log):
    rows = re.findall(r'^\s*([\d.]+) s  s\s+[\d.]+  e [-+\d.]+  speed ([\d.]+)', log.read_text(), re.M)
    return sum(0.1 for t, v in rows if float(t) > 3 and float(v) < 0.3)


summary = {}
for tag in tags:
    d = json.load(open(S / 'L_results' / f'{tag}.json'))['runs']
    seeds = sorted({int(n.rsplit('_s', 1)[1]) for n in d})
    rows = {}
    for job in names:
        rs = [(d[f'L_{tag}_{job}_s{s}'], S / 'runs' / f'L_{tag}_{job}_s{s}.log') for s in seeds if f'L_{tag}_{job}_s{s}' in d]
        rows[job] = dict(contacts=[r['we_hit'] + r['hit_us'] for r, _ in rs], closest=[r['closest'] for r, _ in rs],
                         brake=[r['brake'] for r, _ in rs], laps=[laps_of(f) for _, f in rs], stuck=[stuck_of(f) for _, f in rs], wall=[r['wall_contacts'] for r, _ in rs])
    empty = [d[f'L_{tag}_empty_s{s}'] for s in seeds if f'L_{tag}_empty_s{s}' in d]
    elap = [x for r in empty for x in r['laps'][1:]]
    summary[tag] = dict(rows=rows, empty_lap=sum(elap) / len(elap) if elap else float('nan'),
                        empty_laps=[r['laps'][1:] for r in empty], empty_wall=sum(r['wall_contacts'] for r in empty),
                        empty_notcar=sum(r['not_car_s'] for r in empty))

ref = summary[tags[0]]
print('每格：3 个种子的 碰撞次数 / 最近距离 m / 急刹步数 / 低于 0.3 m/s 的秒数 / 圈数\n')
print('| 位置 | ' + ' | '.join(tags) + ' |'); print('|---|' + '---|' * len(tags))
for job in names:
    cells = []
    for t in tags:
        r = summary[t]['rows'][job]
        cells.append(' · '.join(f'{c}/{cl:.2f}/{b}/{st:.0f}/{l:.1f}' for c, cl, b, st, l in zip(r['contacts'], r['closest'], r['brake'], r['stuck'], r['laps'])))
    print(f'| {job} | ' + ' | '.join(cells) + ' |')
print('\n| 变体 | 碰撞合计 | 有碰撞的运行 | 最近距离 最小 / 中位数 m | 急刹合计 | 停住秒数合计 | 圈数合计 | 擦墙（对物体） | 空赛道平均圈速 s | 空赛道擦墙 | 空赛道误报 s | 通过 |')
print('|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|')
for t in tags:
    rows = summary[t]['rows'].values(); sm = summary[t]
    cont = sum(sum(r['contacts']) for r in rows); runs_c = sum(sum(c > 0 for c in r['contacts']) for r in rows)
    cl = sorted(x for r in rows for x in r['closest']); laps = sum(sum(r['laps']) for r in rows)
    ref_laps = sum(sum(r['laps']) for r in ref['rows'].values())
    pos_ok = all(sum(r['contacts']) == 0 and min(r['closest']) >= 0.25 for r in rows)
    stuck = any(x > 2 for r in rows for x in r['stuck'])
    ok = pos_ok and not stuck and sm['empty_wall'] == 0
    why = [] if ok else [w for w, bad in [('碰撞或 <0.25 m', not pos_ok), ('卡住', stuck), ('空赛道擦墙', sm['empty_wall'] > 0)] if bad]
    print(f'| {t} | {cont} | {runs_c} | {cl[0]:.2f} / {cl[len(cl) // 2]:.2f} | {sum(sum(r["brake"]) for r in rows)} | {sum(sum(r["stuck"]) for r in rows):.0f} | {laps:.1f} | '
          f'{sum(sum(r["wall"]) for r in rows)} | {sm["empty_lap"]:.2f} | {sm["empty_wall"]} | {sm["empty_notcar"]:.1f} | {"**通过**" if ok else "否（" + "、".join(why) + "）"} |')
