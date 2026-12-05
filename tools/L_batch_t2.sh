#!/bin/bash
# T1 A/B second variant on the OLD code (base config from before the sync), then build the synced code, then T2.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
B="overtake:avoid_weight=100 overtake:avoid_distance_m=1.0 overtake:lateral_predict_s=0.5 overtake:growth_mps=0.10"
while kill -0 39831 2>/dev/null; do sleep 5; done
f() { grep --line-buffered -E "^==|^TOTAL|^EMPTY"; }
/usr/bin/python3 L_run.py t1ab_i045_w10k_l015 --base L_base_oldcode/config_mppi_decides --set $B obstacle:influence_distance_m=0.45 obstacle:distance_weight=10000 obstacle:latch_threshold_m=0.15 --dist 2 4 6 9 12 16 --jobs 6 2>&1 | f
echo "T1AB DONE"; date
./build.sh; ls -la overtake_drive tracker_replay; echo "BUILD DONE"; date
/usr/bin/python3 L_run.py t2_e0 --dist 2 4 6 9 12 16 --empty --synthetic jobs_t2.txt --jobs 6 2>&1 | f
/usr/bin/python3 L_run.py t2_e3best --set $B --dist 2 4 6 9 12 16 --empty --synthetic jobs_t2.txt --jobs 6 2>&1 | f
echo "T2 DONE"; date
