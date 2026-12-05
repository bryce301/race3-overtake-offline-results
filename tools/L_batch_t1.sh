#!/bin/bash
# T1 of requests/2026-12-05_T1-T4.md: distance to standing objects (jobs_static.txt) on top of e3best, old (pre-sync) code.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0 overtake:lateral_predict_s=0.5 overtake:growth_mps=0.10"
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag --set $B "$@" --cars --synthetic jobs_static.txt --only p_ --empty --jobs 6 2>&1 | grep --line-buffered -E "^==|^TOTAL|^EMPTY"; }
r t1_base
r t1_i045 obstacle:influence_distance_m=0.45
r t1_i06 obstacle:influence_distance_m=0.6
r t1_i045_w10k obstacle:influence_distance_m=0.45 obstacle:distance_weight=10000
r t1_i06_w10k obstacle:influence_distance_m=0.6 obstacle:distance_weight=10000
r t1_l010 obstacle:latch_threshold_m=0.10
r t1_i045_l010 obstacle:influence_distance_m=0.45 obstacle:latch_threshold_m=0.10
r t1_i045_w10k_l015 obstacle:influence_distance_m=0.45 obstacle:distance_weight=10000 obstacle:latch_threshold_m=0.15
echo BATCH DONE
