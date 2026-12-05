#!/bin/bash
# Controls for the sideslip lines: same column of zeros (tracking pulls the sideslip to 0 everywhere), and only the
# sideslip penalty off; then seeds 3-5 for v5 and the best two, to see the seed spread.
cd "$(dirname "$0")"; source ~/ros_env.sh >/dev/null 2>&1
r() { tag=$1; shift; /usr/bin/python3 L_run.py $tag "$@" --cars --empty --empty-seconds 80 --jobs 6 2>&1 | grep --line-buffered -E "^==|^EMPTY"; }
L() { echo mppi:raceline_path=/home/nvidia/f1tenth_ws/final_project/f1tenth_mppi_overtake_cc_test/waypoints/race3_fast_cc_v5_slip_$1.csv; }
r s_all0_w200 --set $(L all0) weights:reference_tracking.sideslip=200 weights:sideslip_limit.weight=0
r s_v5_free --set weights:sideslip_limit.weight=0
r s_v5_more --seeds 3 4 5
r s_all20_w200_more --seeds 3 4 5 --set $(L all20) weights:reference_tracking.sideslip=200 weights:sideslip_limit.weight=0
r s_all15_w200_more --seeds 3 4 5 --set $(L all15) weights:reference_tracking.sideslip=200 weights:sideslip_limit.weight=0
r s_all0_w200_more --seeds 3 4 5 --set $(L all0) weights:reference_tracking.sideslip=200 weights:sideslip_limit.weight=0
echo SLIP2 DONE
