#!/bin/bash
# Local batch after the 12-05 plan update (超车测试说明与计划.md §5): E2, E3, E5 on top of the best E1 setting
# (avoid_weight 100, avoid_distance_m 1.0), all 6 distances, seeds 0-2, + empty track; E6 = standing cars x_stopped_* of
# jobs_special.txt for the base config and the E1 setting. E4 dropped (cancelled in the plan). No source changes.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0"
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag "$@" --jobs 6 2>&1 | grep --line-buffered -E "^==|^TOTAL|^EMPTY"; }
for v in 1.0 0.5 0.1; do r e2_nls$v --set $B overtake:near_lateral_scale=$v --dist 2 4 6 9 12 16 --empty; done
for p in 0.3 0.5 1.0; do for g in 0 0.05 0.10; do [ $p = 0.3 ] && [ $g = 0 ] && continue
  r e3_lp${p}_g$g --set $B overtake:lateral_predict_s=$p overtake:growth_mps=$g --dist 2 4 6 9 12 16 --empty; done; done
r e5_cw120k --set $B weights:crash.weight=120000 --dist 2 4 6 9 12 16 --empty
r e5_cb0.40 --set $B weights:crash.buffer=0.40 --dist 2 4 6 9 12 16 --empty
r e5_cw120k_cb0.40 --set $B weights:crash.weight=120000 weights:crash.buffer=0.40 --dist 2 4 6 9 12 16 --empty
r e6_base --cars --synthetic jobs_special.txt --only x_stopped
r e6_e1best --set $B --cars --synthetic jobs_special.txt --only x_stopped
echo BATCH DONE
