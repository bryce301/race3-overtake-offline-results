#!/bin/bash
# T5 of requests/2026-12-05_T5-T6_hairpins.md: drift through the hairpins, empty track only, 3 seeds, 80 s, new (synced) code.
# Drift variants first (user, 16:10). t5_d30_w1000_yaw skipped: reference_tracking.yaw_rate is already 0.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
L() { echo "mppi:raceline_path=/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints/race3_fast_cc_$1.csv"; }
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag --set "$@" --cars --empty --empty-seconds 80 --jobs 6 2>&1 | grep --line-buffered -E "^==|^EMPTY"; }
F="weights:sideslip_limit.weight=0"
r t5_d15_w200  $(L v6_drift15) weights:reference_tracking.sideslip=200 $F
r t5_d30_w200  $(L v6_drift30) weights:reference_tracking.sideslip=200 $F
r t5_d30_w1000 $(L v6_drift30) weights:reference_tracking.sideslip=1000 $F
r t5_d45_w1000 $(L v6_drift45) weights:reference_tracking.sideslip=1000 $F
r t5_v5        $(L v5_trial)
r t5_grip55    $(L v6_grip_lat55)
r t5_grip55_free $(L v6_grip_lat55) $F
echo T5 DONE; date
