#!/usr/bin/env bash
# اجرای پنل وب تنظیمات و پیش‌نمایش زنده در http://127.0.0.1:8000
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] && set -a && . ./.env && set +a

if [ ! -d .venv ]; then
  echo "==> ساخت محیط مجازی پایتون (.venv)..."
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi

HOST="${WEB_HOST:-127.0.0.1}"
PORT="${WEB_PORT:-${PORT:-8000}}"

echo "🚀 پنل وب در آدرس http://${HOST}:${PORT} در حال اجراست..."
exec .venv/bin/uvicorn web.app:app --host "$HOST" --port "$PORT"
