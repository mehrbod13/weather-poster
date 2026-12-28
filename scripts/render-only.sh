#!/usr/bin/env bash
# Render the weather poster without sending to Telegram (reads settings from config.json).
# Examples:
#   bash scripts/render-only.sh
#   bash scripts/render-only.sh --date 2026-12-28 --quality medium
#   bash scripts/render-only.sh --width 2400 --save-svg
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN="python3"
if [ -x .venv/bin/python ]; then
  PYTHON_BIN=".venv/bin/python"
else
  echo "Warning: .venv not found; falling back to system python3." >&2
fi

exec "$PYTHON_BIN" src/runner.py "$@"
