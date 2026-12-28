#!/usr/bin/env bash
# Full project setup: create Python virtual environment (.venv), install Node & Python deps,
# and initialize config.json and .env from examples if missing.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Checking prerequisites (Node.js >= 18 and Python >= 3.10)..."
command -v node >/dev/null 2>&1 || { echo "Error: Node.js (>= 18) is not installed." >&2; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "Error: npm is not installed." >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Error: Python 3 is not installed." >&2; exit 1; }

NODE_MAJOR="$(node -p "process.versions.node.split('.')[0]")"
if [ "$NODE_MAJOR" -lt 18 ]; then
  echo "Error: Node.js >= 18 is required (found $(node -v))." >&2
  exit 1
fi

python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' || {
  echo "Error: Python >= 3.10 is required." >&2
  exit 1
}

echo "==> Installing Node.js dependencies..."
npm install

echo "==> Creating/updating Python virtual environment (.venv)..."
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q

if [ ! -f config.json ]; then
  cp config.example.json config.json
  echo "==> Created config.json from config.example.json."
fi

if [ ! -f .env ]; then
  install -m 600 .env.example .env
  echo "==> Created .env from .env.example (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)."
fi

echo ""
echo "Setup complete."
echo "  Web dashboard:          bash scripts/run-web.sh"
echo "  Render poster only:     bash scripts/render-only.sh"
echo "  Render and send daily:  bash scripts/run-daily.sh"
