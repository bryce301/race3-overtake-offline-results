#!/bin/bash
# T5 follow-up: the best drift variant (t5_d15_w200) plus the Levine drift profile changes (velocity_profile 300 / 5,
# motor_current_rate_aps 0.0002; wheel_slip is 0 in both already). Also on t5_d30_w1000 (Levine's own sideslip weight).
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag --set "$@" --cars --empty --empty-seconds 80 --jobs 6 2>&1 | grep --line-buffered -E "^==|^EMPTY"; }
LEV="weights:velocity_profile.weight=300 weights:velocity_profile.over_weight=5 weights:control_rate.motor_current_rate_aps=0.0002 weights:sideslip_limit.weight=0"
r t5_d15_w200_lev  mppi:raceline_path=/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints/race3_fast_cc_v6_drift15.csv weights:reference_tracking.sideslip=200 $LEV
r t5_d30_w1000_lev mppi:raceline_path=/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints/race3_fast_cc_v6_drift30.csv weights:reference_tracking.sideslip=1000 $LEV
echo T5B DONE
