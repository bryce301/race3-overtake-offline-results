#!/bin/bash
# Copies the local test record, per-run results, configs, scripts and compressed logs into the public results repo and pushes.
# usage: L_publish.sh "commit message"
set -e
S=$(cd "$(dirname "$0")" && pwd); R=/home/bryce/race3-overtake-offline-results
mkdir -p $R/results $R/configs $R/logs $R/tools
cp $S/L_results/本机测试记录.md $R/README.md
cat >> $R/README.md <<'MD'

## 6. 这个仓库里的文件

| 位置 | 内容 | 在本机的位置（相对 `final_project/test/mppi/overtake_cc/`） |
|---|---|---|
| `results/<TAG>.json` | 每组每次运行的数字（`L_run.py` 产出） | `L_results/` |
| `results/batch*.txt`、`results/t*_table.md` | 批次的屏幕输出、各 T 的明细表 | `L_results/` |
| `configs/<TAG>_s<种子>/` | 每次运行用的完整配置 | `L_cfg/` |
| `logs/<TAG>.tar.gz` | 每组所有运行的日志（`overtake_drive` 的输出，含 0.1 s 一行的轨迹） | `runs/L_<TAG>_*.log` |
| `tools/` | `L_run.py`、`L_static_report.py`、`L_ab_report.py`、批次脚本、本发布脚本、静止物体位置表、同步前的源码备份 | 同目录 |

位姿文件（`runs/*.poses`）太大，没有上传。所有源码和模拟器都是 Jetson 上的原样，没有改动。
MD
cp $S/L_results/*.json $S/L_results/batch*.txt $S/L_results/t*_table.md $R/results/ 2>/dev/null || true
rsync -a --delete $S/L_cfg/ $R/configs/
cp $S/L_*.py $S/L_batch*.sh $S/L_publish.sh $S/L_code_before_T2.tar.gz $S/jobs_static.txt $S/jobs_t2.txt $R/tools/
for j in $S/L_results/*.json; do t=$(basename $j .json); f=$R/logs/$t.tar.gz
  if [ ! -f $f ] || [ -n "$(find $S/runs -name "L_${t}_*.log" -newer $f | head -1)" ]; then
    (cd $S/runs && tar czf $f L_${t}_*.log); fi; done
[ -n "$(ls $S/runs/L_rep*.log 2>/dev/null)" ] && (cd $S/runs && tar czf $R/logs/rep.tar.gz L_rep*.log)
cd $R; [ -d .git ] || git init -q -b main
git add -A; git commit -q -m "$1" || echo "nothing to commit"
git push -q origin main 2>&1 | tail -2 || true
