#!/usr/bin/env python3
"""Local (x86) runner for the test plan in f1tenth_ws/超车测试说明与计划.md. Runs are named L_<tag>_..., configs go to
L_cfg/, logs to runs/ like sweep_replay.sh (same command line: OPP_REPLAY, TRACE=5, POSES, map, walls).

The local GPU gives other (but deterministic) results than the Jetson for the same seed, so every variant runs with
several MPPI seeds (mppi.yaml seed).

usage: L_run.py TAG [--base DIR] [--set FILE:key=value ...] [--cars A B] [--dist 6 12] [--seeds 0 1 2] [--empty]
                    [--synthetic JOBS.txt [--only PATTERN]] [--seconds 80] [--jobs 6]
  --synthetic: also run the lines of a sweep.sh job list (NAME CONFIG SCALE AHEAD_M OFFSET_M [LINE]) with this variant's
  config instead of CONFIG (same environment as sweep.sh: OPPONENT, PROFILE=own_speed_profile.txt, OPP_LINE).
  FILE: overtake | mppi | weights | obstacle; key may be dotted (crash.weight). Values are YAML.
  Summary: L_results/<TAG>.json and a table on stdout.
"""
import argparse, json, os, re, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import yaml

S = Path(__file__).resolve().parent
F = Path('/home/nvidia/f1tenth_ws/final_project')
REPLAY = {'A': S / 'lines/frontcar_10laps_replay.txt', 'B': S / 'lines/frontcar_5laps_mppi_replay.txt'}
ROW = {'A': {2: 1374, 4: 1391, 6: 1408, 9: 1438, 12: 1468, 16: 1523},
       'B': {2: 1182, 4: 1217, 6: 1253, 9: 1305, 12: 1357, 16: 1424}}

ap = argparse.ArgumentParser()
ap.add_argument('tag'); ap.add_argument('--base', default=str(S / 'config_mppi_decides'))
ap.add_argument('--set', nargs='*', default=[]); ap.add_argument('--cars', nargs='*', default=['A', 'B'])
ap.add_argument('--dist', nargs='*', type=int, default=[6, 12]); ap.add_argument('--seeds', nargs='+', type=int, default=[0, 1, 2])
ap.add_argument('--empty', action='store_true'); ap.add_argument('--seconds', type=float, default=80)
ap.add_argument('--empty-seconds', type=float, default=60); ap.add_argument('--jobs', type=int, default=6)
ap.add_argument('--synthetic'); ap.add_argument('--only', default='')
a = ap.parse_args()


def make_config(seed):
    d = S / 'L_cfg' / f'{a.tag}_s{seed}'
    shutil.rmtree(d, ignore_errors=True); shutil.copytree(a.base, d)
    edits = [('mppi', ['seed'], seed)]
    for item in a.set:
        fk, v = item.split('=', 1); f, k = fk.split(':', 1)
        edits.append((f, k.split('.'), yaml.safe_load(v)))
    for f in sorted({e[0] for e in edits}):
        p = d / f'{f}.yaml'; text = p.read_text()
        for ff, keys, v in edits:
            if ff != f:
                continue
            if len(keys) == 1:   # top-level key: replace the line, keep the comments
                pat = re.compile(rf'^{re.escape(keys[0])}:.*$', re.M)
                assert pat.search(text), f'{f}.yaml has no top-level {keys[0]}'
                text = pat.sub(f'{keys[0]}: {json.dumps(v)}', text, count=1)
            else:                # nested key: rewrite through YAML (comments of this file are lost)
                doc = yaml.safe_load(text); node = doc
                for k in keys[:-1]:
                    node = node[k]
                assert keys[-1] in node, f'{f}.yaml has no {".".join(keys)}'
                node[keys[-1]] = v
                text = yaml.safe_dump(doc, sort_keys=False)
        p.write_text(text)
    return d


def run(job):
    name, cfg, car, dist = job
    env = dict(os.environ, TRACE='5', POSES=str(S / 'runs' / f'{name}.poses'))
    secs = a.seconds
    if isinstance(car, list):   # sweep.sh line: scale, ahead, offset [, line]
        env.update(OPPONENT=' '.join(car[:3]), PROFILE=str(S / 'own_speed_profile.txt'))
        if len(car) > 3:
            env['OPP_LINE'] = str(S / 'lines' / f'{car[3]}.csv')
        car, dist = 'syn:' + ' '.join(car), None
    elif car:
        env['OPP_REPLAY'] = f'{REPLAY[car]} 0 {ROW[car][dist]}'
    else:
        secs = a.empty_seconds
    with open(S / 'runs' / f'{name}.log', 'w') as log:
        subprocess.run([S / 'overtake_drive', cfg, '11.29codex/maps/race3_map.yaml', 'test/mppi/race3_cc/race3_walls.csv', str(secs)],
                       env=env, stdout=log, stderr=subprocess.STDOUT, cwd=F)
    return name, parse(S / 'runs' / f'{name}.log', car, dist)


def parse(path, car, dist):
    t = path.read_text()
    g = lambda p, d=None: (m[1] if (m := re.search(p, t)) else d)
    laps = [float(x) for x in (g(r'lap times \[s\]:([\d. ]*)', '') or '').split()]
    r = dict(car=car or 'empty', dist=dist, laps=laps,
             wall_contacts=len(re.findall(r'^  WALL contact', t, re.M)), wall_closest=float(g(r'wall: closest ([\d.]+)', 'nan')),
             brake=int(g(r'emergency-brake steps (\d+)', 0)), not_car_s=float(g(r'not a car seen ([\d.]+) s', 'nan')),
             solve_ms=float(g(r'solve, car in view\s*: median ([\d.]+)', g(r'solve, no car in view: median ([\d.]+)', 'nan'))))
    if car and car.startswith('syn:'):
        r.update(passed=int(g(r'passed (\d+) times', 0)), we_hit=int(g(r'we hit it (\d+)', 0)), hit_us=int(g(r'it hit us (\d+)', 0)),
                 closest=float(g(r'contacts: .*closest ([\d.]+) m', 'nan')), passed_back=len(re.findall(r'it passed us back', t)))
    elif car:
        r.update(passed=int(g(r'passed (\d+) times', 0)), we_hit=int(g(r'we hit it (\d+)', 0)), hit_us=int(g(r'it hit us (\d+)', 0)),
                 closest=float(g(r'contacts: .*closest ([\d.]+) m', 'nan')), passed_back=len(re.findall(r'it passed us back', t)))
    return r


(S / 'runs').mkdir(exist_ok=True); (S / 'L_results').mkdir(exist_ok=True)
jobs = []
for seed in a.seeds:
    cfg = make_config(seed)
    for car in a.cars:
        for dist in a.dist:
            jobs.append((f'L_{a.tag}_{car}{dist}_s{seed}', cfg, car, dist))
    if a.empty:
        jobs.append((f'L_{a.tag}_empty_s{seed}', cfg, None, None))
    if a.synthetic:
        for line in open(a.synthetic):
            w = line.split()
            if len(w) >= 5 and a.only in w[0]:
                jobs.append((f'L_{a.tag}_{w[0]}_s{seed}', cfg, w[2:], None))
with ThreadPoolExecutor(a.jobs) as ex:
    res = dict(ex.map(run, jobs))
(S / 'L_results' / f'{a.tag}.json').write_text(json.dumps(dict(base=a.base, set=a.set, seeds=a.seeds, runs=res), indent=1) + '\n')

print(f'== {a.tag}  {" ".join(a.set) or "(base)"}')
print(f'{"run":24} {"pass":>4} {"back":>4} {"weHit":>5} {"hitUs":>5} {"wall":>4} {"close":>5} {"wallcl":>6} {"brake":>5} {"notcar":>6}  laps')
for n, r in res.items():
    c = r['car'] != 'empty'
    print(f'{n:24} {r.get("passed", "-"):>4} {r.get("passed_back", "-"):>4} {r.get("we_hit", "-"):>5} {r.get("hit_us", "-"):>5} '
          f'{r["wall_contacts"]:4d} {r.get("closest", float("nan")) if c else float("nan"):5.2f} {r["wall_closest"]:6.2f} {r["brake"]:5d} '
          f'{r["not_car_s"]:6.1f}  {" ".join(f"{x:.2f}" for x in r["laps"])}')
cars = [r for r in res.values() if r['car'] != 'empty']; empt = [r for r in res.values() if r['car'] == 'empty']
if cars:
    tot = lambda k: sum(r[k] for r in cars)
    clean = sum(r['passed'] > 0 and r['we_hit'] == 0 and r['wall_contacts'] == 0 and r['closest'] >= 0.15 and r['passed_back'] == 0 for r in cars)
    print(f'TOTAL {len(cars)} runs: passed in {sum(r["passed"] > 0 for r in cars)}, we_hit {tot("we_hit")}, hit_us {tot("hit_us")}, '
          f'wall {tot("wall_contacts")}, passed_back {tot("passed_back")}, closest min {min(r["closest"] for r in cars):.2f} '
          f'median {sorted(r["closest"] for r in cars)[len(cars) // 2]:.2f}, brake {tot("brake")}, clean(pass, no hit/wall, >=0.15, not passed back) {clean}')
if empt:
    print(f'EMPTY: lap times {[r["laps"][1:] for r in empt]}, wall {sum(r["wall_contacts"] for r in empt)}, not-a-car {sum(r["not_car_s"] for r in empt):.1f} s')
