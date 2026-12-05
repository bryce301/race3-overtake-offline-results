#!/bin/bash
# E2-E6 of 超车测试说明与计划.md on top of the best E1 setting (avoid_weight 100, avoid_distance_m 1.0); all 6 distances, seeds 0-2, + empty track.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0"
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag --set $B "$@" --dist 2 4 6 9 12 16 --empty --jobs 6 2>&1 | grep -E "^==|^TOTAL|^EMPTY"; }
r e1best
for v in 1.0 0.5 0.1; do r e2_nls$v overtake:near_lateral_scale=$v; done
for p in 0.3 0.5 1.0; do for g in 0 0.05 0.10; do [ $p = 0.3 ] && [ $g = 0 ] && continue; r e3_lp${p}_g$g overtake:lateral_predict_s=$p overtake:growth_mps=$g; done; done
for c in 3 5; do r e4_cs$c overtake:confirm_scans=$c; done
r e4_mp2 overtake:min_points=2
for b in 0.05 0.10; do r e4_br$b overtake:box_rear_m=$b; done
r e5_cw120k weights:crash.weight=120000
r e5_cb0.40 weights:crash.buffer=0.40
r e5_cw120k_cb0.40 weights:crash.weight=120000 weights:crash.buffer=0.40
r e6_fw0.2 overtake:follow_within_m=0.2
