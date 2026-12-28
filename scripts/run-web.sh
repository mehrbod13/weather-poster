#!/usr/bin/env bash
# Launch the FastAPI configuration & live preview web dashboard (default: http://127.0.0.1:8000).
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
  echo "==> Creating Python virtual environment (.venv)..."
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi

# Read only WEB_HOST / WEB_PORT / PORT safely from .env without sourcing it as bash.
ENV_HOST="$(.venv/bin/python -c 'from src.config_manager import read_env; print(read_env().get("WEB_HOST", ""))')"
ENV_PORT="$(.venv/bin/python -c 'from src.config_manager import read_env; e=read_env(); print(e.get("WEB_PORT") or e.get("PORT") or "")')"

HOST="${WEB_HOST:-${ENV_HOST:-127.0.0.1}}"
PORT="${WEB_PORT:-${PORT:-${ENV_PORT:-8000}}}"

if ! [[ "$PORT" =~ ^[0-9]+$ ]] || [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
  echo "Error: invalid port value: $PORT" >&2
  exit 1
fi

if [ "$HOST" != "127.0.0.1" ] && [ "$HOST" != "localhost" ] && [ "$HOST" != "::1" ]; then
  echo "Warning: binding dashboard to non-loopback host (${HOST}). Configure DASHBOARD_TOKEN or an authenticated reverse proxy." >&2
fi

export WEB_HOST="$HOST"
echo "Starting web dashboard at http://${HOST}:${PORT} ..."
exec .venv/bin/uvicorn web.app:app --host "$HOST" --port "$PORT"
