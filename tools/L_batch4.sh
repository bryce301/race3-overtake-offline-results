#!/bin/bash
# E7 (dt 0.05, plan §6) and E8 (regression on jobs_corners.txt + jobs_special.txt) for the current best setting
# (avoid 100 / 1.0, near_lateral_scale 0.25, lateral_predict_s 0.5, growth_mps 0.10); E8 also for the base config.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0 overtake:lateral_predict_s=0.5 overtake:growth_mps=0.10"
M005=/home/nvidia/f1tenth_ws/final_project/test/residual_race3_hold005/out/dynamics_model.json
D7="mppi:dynamics_model=$M005 mppi:dt=0.05 mppi:horizon=30 mppi:control_delay_steps=2 mppi:noise_smoothing_window=13"
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag "$@" --jobs 6 2>&1 | grep --line-buffered -E "^==|^TOTAL|^EMPTY"; }
r e7_dt005 --set $B $D7 --dist 2 4 6 9 12 16 --empty
r e7_dt005_latch8 --set $B $D7 mppi:obstacle_latch_brake_steps=8 --dist 2 4 6 9 12 16 --empty
r e8_e3best --set $B --cars --synthetic jobs_corners.txt
r e8_e3best_special --set $B --cars --synthetic jobs_special.txt
r e8_base --cars --synthetic jobs_corners.txt
r e8_base_special --cars --synthetic jobs_special.txt
echo BATCH DONE
