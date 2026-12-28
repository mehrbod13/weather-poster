#!/usr/bin/env bash
# راه‌اندازی کامل پروژه: ساخت محیط مجازی پایتون (.venv)، نصب وابستگی‌های Node و Python،
# و ایجاد فایل‌های اولیه config.json و .env در صورت نبودن.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> بررسی پیش‌نیازها (Node.js و Python 3)..."
command -v node >/dev/null 2>&1 || { echo "❌ Node.js (نسخه ۱۸ یا بالاتر) نصب نیست."; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "❌ npm نصب نیست."; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3 نصب نیست."; exit 1; }

echo "==> نصب وابستگی‌های Node.js..."
npm install

echo "==> ایجاد و به‌روزرسانی محیط مجازی پایتون (.venv)..."
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q

if [ ! -f config.json ]; then
  cp config.example.json config.json
  echo "==> فایل config.json از روی نمونه ساخته شد."
fi

if [ ! -f .env ]; then
  cp .env.example .env
  chmod 600 .env
  echo "==> فایل .env از روی نمونه ساخته شد (توکن و chat_id را در آن یا در پنل وب وارد کنید)."
fi

echo ""
echo "✅ راه‌اندازی با موفقیت انجام شد!"
echo "   برای باز کردن پنل وب اجرا کنید:  bash scripts/run-web.sh"
echo "   برای رندر تکی پوستر اجرا کنید:   bash scripts/render-only.sh"
echo "   برای رندر و ارسال روزانه:        bash scripts/run-daily.sh"
