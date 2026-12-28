#!/usr/bin/env bash
# رندر پوستر هواشناسی بدون ارسال به تلگرام (خواندن شهر، کیفیت و منطقه زمانی از config.json)
# مثال‌ها:
#   bash scripts/render-only.sh
#   bash scripts/render-only.sh --date 2026-12-28 --quality medium
#   bash scripts/render-only.sh --width 2400 --save-svg
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN="python3"
[ -x .venv/bin/python ] && PYTHON_BIN=".venv/bin/python"

exec "$PYTHON_BIN" src/runner.py "$@"
