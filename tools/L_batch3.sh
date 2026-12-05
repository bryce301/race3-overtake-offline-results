#!/bin/bash
# After L_batch2.sh: E5 and E6 again on top of the best E3 setting (avoid 100 / 1.0, near_lateral_scale 0.25,
# lateral_predict_s 0.5, growth_mps 0.10). Waits for batch2 to finish first.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
until grep -q "BATCH DONE" L_results/batch2.txt; do sleep 20; done
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0 overtake:lateral_predict_s=0.5 overtake:growth_mps=0.10"
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag "$@" --jobs 6 2>&1 | grep --line-buffered -E "^==|^TOTAL|^EMPTY"; }
r e3best --set $B --dist 2 4 6 9 12 16 --empty
r e5b_cw120k --set $B weights:crash.weight=120000 --dist 2 4 6 9 12 16 --empty
r e5b_cb0.40 --set $B weights:crash.buffer=0.40 --dist 2 4 6 9 12 16 --empty
r e5b_cw120k_cb0.40 --set $B weights:crash.weight=120000 weights:crash.buffer=0.40 --dist 2 4 6 9 12 16 --empty
r e6_e3best --set $B --cars --synthetic jobs_special.txt --only x_stopped
echo BATCH DONE
