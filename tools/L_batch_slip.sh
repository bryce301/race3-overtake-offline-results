#!/bin/bash
# Sideslip targets in every corner (user 16:30): v5 shape and speed + sideslip column (L_make_slip_line.py), current config,
# only reference_tracking.sideslip and sideslip_limit.weight=0 changed. Empty track, 3 seeds, 80 s. Reference: t5_v5.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
r() { tag=$1; line=$2; w=$3; /usr/bin/python3 L_run.py $tag --set mppi:raceline_path=/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints/race3_fast_cc_v5_slip_$line.csv weights:reference_tracking.sideslip=$w weights:sideslip_limit.weight=0 --cars --empty --empty-seconds 80 --jobs 6 2>&1 | grep --line-buffered -E "^==|^EMPTY"; }
r s_all5_w200 all5 200
r s_all10_w200 all10 200
r s_all15_w200 all15 200
r s_all20_w200 all20 200
r s_all10_w1000 all10 1000
r s_all20_w1000 all20 1000
echo SLIP DONE
