#!/bin/bash
# 每日趋势日报运行脚本
# 用法: bash scripts/run_daily.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] 开始运行 China Trend Watch..."

# 激活虚拟环境（如果存在）
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

python -m trend_watch.main >> logs/run.log 2>&1

EXIT_CODE=$?
if [ $EXIT_CODE -eq 0 ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 运行成功"
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 运行失败，退出码: $EXIT_CODE"
fi

exit $EXIT_CODE
