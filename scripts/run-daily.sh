#!/usr/bin/env bash
# Render the daily weather poster from config.json and send it to Telegram.
# Suitable for Cron and systemd timers.
# Examples:
#   bash scripts/run-daily.sh
#   bash scripts/run-daily.sh --date 2026-12-28 --quality ultra
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN="python3"
if [ -x .venv/bin/python ]; then
  PYTHON_BIN=".venv/bin/python"
else
  echo "Warning: .venv not found; falling back to system python3." >&2
fi

exec "$PYTHON_BIN" src/runner.py --send "$@"
