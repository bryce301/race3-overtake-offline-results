#!/bin/bash
# T1 follow-up: the two best T1 variants (none passed) on cars A/B at 6 distances, to check overtaking is not worse than e3best.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0 overtake:lateral_predict_s=0.5 overtake:growth_mps=0.10"
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag --set $B "$@" --dist 2 4 6 9 12 16 --jobs 6 2>&1 | grep --line-buffered -E "^==|^TOTAL|^EMPTY"; }
r t1ab_i045_w10k obstacle:influence_distance_m=0.45 obstacle:distance_weight=10000
r t1ab_i045_w10k_l015 obstacle:influence_distance_m=0.45 obstacle:distance_weight=10000 obstacle:latch_threshold_m=0.15
echo BATCH DONE
