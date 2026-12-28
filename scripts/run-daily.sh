#!/usr/bin/env bash
# رندر پوستر روزانه بر اساس config.json و ارسال خودکار به تلگرام
# مناسب برای Cron و Systemd Timer
# مثال:
#   bash scripts/run-daily.sh
#   bash scripts/run-daily.sh --date 2026-12-28 --quality ultra
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] && set -a && . ./.env && set +a

PYTHON_BIN="python3"
[ -x .venv/bin/python ] && PYTHON_BIN=".venv/bin/python"

exec "$PYTHON_BIN" src/runner.py --send "$@"
