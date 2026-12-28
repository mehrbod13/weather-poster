<div align="center">

# Weather Poster Telegram

**تولید و ارسال خودکار پوستر اینفوگرافیک ۲۴ ساعتهٔ هواشناسی به زبان فارسی در تلگرام**

مبتنی بر داده‌های واقعی [Open-Meteo](https://open-meteo.com/) · رندر برداری با `@resvg/resvg-js` · پنل مدیریت وب با `FastAPI`

![Version](https://img.shields.io/badge/version-2.2.0-0ea5e9?style=flat-square)
![Python](https://img.shields.io/badge/python-%3E%3D3.10-3776ab?style=flat-square)
![Node](https://img.shields.io/badge/node-%3E%3D18-339933?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-10b981?style=flat-square)

[پیش‌نمایش](#پیش‌نمایش) · [ویژگی‌ها](#ویژگی‌ها) · [نصب](#نصب) · [اجرا](#اجرا) · [پیکربندی](#پیکربندی) · [ساختار پروژه](#ساختار-پروژه)

</div>

---

## پیش‌نمایش

### نمونهٔ پوسترها

<div align="center">
<table>
  <tr>
    <td align="center">
      <img src="assets/images/poster-sunny.png" alt="نمونه پوستر هواشناسی تهران - تم آفتابی" height="340" />
      <br />
      <sub>تم آفتابی · تقویم شمسی</sub>
    </td>
    <td align="center">
      <img src="assets/images/poster-snowy.png" alt="نمونه پوستر هواشناسی تهران - تم برفی با احتمال بارش" height="340" />
      <br />
      <sub>تم برفی · حلقهٔ احتمال بارش ساعتی</sub>
    </td>
  </tr>
</table>
</div>

### پنل مدیریت وب

<div align="center">
<table>
  <tr>
    <td align="center">
      <img src="assets/images/panel-desktop.png" alt="پنل مدیریت وب - نسخه دسکتاپ" height="340" />
      <br />
      <sub>نسخهٔ دسکتاپ</sub>
    </td>
    <td align="center">
      <img src="assets/images/panel-mobile.png" alt="پنل مدیریت وب - نسخه موبایل" height="340" />
      <br />
      <sub>نسخهٔ موبایل</sub>
    </td>
  </tr>
</table>
</div>

---

## ویژگی‌ها

| قابلیت | توضیح |
| :--- | :--- |
| **هر شهر و منطقهٔ زمانی** | جستجوی زنده از Open-Meteo Geocoding و محاسبهٔ دقیق طلوع، غروب و ساعت محلی |
| **بدون دادهٔ ساختگی** | در صورت قطعی Open-Meteo، هیچ پوستر جعلی تولید یا ارسال نمی‌شود |
| **کیفیت انعطاف‌پذیر** | ۴ سطح آماده (`1200px` تا `4800px`) یا عرض دلخواه (`600`–`6000`) + ذخیرهٔ `SVG` |
| **پنل وب واکنش‌گرا** | تنظیم شهر، ظاهر، واحدها، تست ربات، کشف `chat_id`، کپشن، پیش‌نمایش و گالری |
| **ارسال هوشمند تلگرام** | حالت‌های `document`، `photo` و `both` + ارسال بی‌صدا و کپشن پویا |
| **امنیت و پایداری** | نوشتن اتمی `.env` با دسترسی `0600`، اعتبارسنجی مسیرها و محافظت `Host`/`Origin`/CSRF |

---

## نصب

پیش‌نیازها: **Node.js `>= 18`** و **Python `>= 3.10`** (با ماژول `venv`).

### ۱. نصب سریع (پیشنهادی)

اسکریپت نصب به‌صورت خودکار پیش‌نیازها را بررسی می‌کند، وابستگی‌های Node.js و `.venv` را می‌سازد و فایل‌های `config.json` و `.env` (با دسترسی `600`) را آماده می‌کند:

<div dir="ltr" align="left">

```bash
bash scripts/setup.sh
```

</div>

### ۲. نصب دستی

<div dir="ltr" align="left">

```bash
# 1. Install Node.js dependencies
npm install

# 2. Create and activate Python virtual environment
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. Create local configuration files
cp config.example.json config.json
install -m 600 .env.example .env
```

</div>

---

## اجرا

### پنل وب (پیشنهادی)

<div dir="ltr" align="left">

```bash
bash scripts/run-web.sh
```

</div>

سپس `http://127.0.0.1:8000` را در مرورگر باز کنید. در صورت نبودن پیش‌نیاز رندر، پنل به‌صورت خودکار از طریق مودال راهنمای نصب را نمایش می‌دهد.

### خط فرمان (CLI)

<div dir="ltr" align="left">

```bash
# Render using config.json
bash scripts/render-only.sh

# Render a specific date and quality preset
bash scripts/render-only.sh --date 2026-12-28 --quality medium

# Custom width with SVG output
bash scripts/render-only.sh --width 2400 --save-svg

# Override poster theme
bash scripts/render-only.sh --theme rain

# Render and send to Telegram
bash scripts/run-daily.sh
```

</div>

### زمان‌بندی روزانه (Cron)

دستور دقیق متناسب با مسیر پروژه در تب **زمان‌بندی** پنل وب ساخته می‌شود. نمونهٔ روزانه ساعت ۶ صبح به وقت تهران:

<div dir="ltr" align="left">

```cron
0 6 * * * cd '/path/to/weather-poster-telegram' && TZ='Asia/Tehran' bash scripts/run-daily.sh >> output/cron.log 2>&1
```

</div>

---

## پیکربندی

### سطوح کیفیت (`output.quality`)

| مقدار | ابعاد (px) | کاربرد |
| :--- | :--- | :--- |
| `low` | `1200×1600` | پیش‌نمایش سریع |
| `medium` | `2400×3200` | تعادل حجم و وضوح |
| `high` | `3600×4800` | پیش‌فرض برای موبایل و دسکتاپ |
| `ultra` | `4800×6400` | حداکثر وضوح (`document`) |
| `custom` | `600`–`6000` | عرض دلخواه با `output.width` |

### متغیرهای کپشن (`telegram.caption_template`)

<div dir="ltr" align="left">

`{city}` · `{region}` · `{date}` · `{weekday}` · `{day}` · `{month}` · `{year}` · `{temp_min}` · `{temp_max}` · `{temp_avg}` · `{condition}` · `{precipitation}` · `{humidity}` · `{wind_max}` · `{sunrise}` · `{sunset}`

</div>

> در صورت اجرای پنل روی آدرس غیرمحلی (`WEB_HOST=0.0.0.0`)، متغیر `DASHBOARD_TOKEN` را تنظیم کنید تا مسیرهای `/api/*` با `Authorization: Bearer <token>` محافظت شوند.

---

## تست‌ها

<div dir="ltr" align="left">

```bash
# Node.js tests (poster engine & CLI validation)
npm run test:node

# Python tests (config, security & isolated API checks)
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -s tests -v
```

</div>

---

## ساختار پروژه

<div dir="ltr" align="left">

```text
weather-poster-telegram/
├── assets/
│   ├── fonts/               # Vazirmatn & Lalezar (SIL OFL 1.1)
│   └── images/              # README posters & dashboard screenshots
├── output/                  # Generated PNG/SVG output (gitignored)
├── scripts/
│   ├── setup.sh             # Automated setup
│   ├── run-web.sh           # Launch FastAPI dashboard
│   ├── render-only.sh       # CLI render only
│   └── run-daily.sh         # Daily render & Telegram send
├── src/
│   ├── poster-engine.mjs    # Pure SVG engine & weather calculations
│   ├── render-poster.mjs    # Headless CLI renderer (@resvg/resvg-js)
│   ├── poster-auto.html     # Dev-only local browser preview
│   ├── config_manager.py    # Pydantic config & atomic .env helpers
│   ├── telegram.py          # Telegram Bot API client
│   └── runner.py            # Render & send orchestrator
├── tests/                   # Node.js & Python unit tests
├── web/
│   ├── app.py               # FastAPI backend
│   └── templates/index.html # Responsive RTL web UI
├── .env.example
├── config.example.json
├── package.json
├── requirements.txt
├── requirements-dev.txt
└── LICENSE
```

</div>

---

## مجوزها

کد پروژه تحت مجوز **MIT** منتشر شده است ([LICENSE](LICENSE)). فونت‌های `Vazirmatn` و `Lalezar` تحت مجوز **SIL Open Font License 1.1** هستند ([Vazirmatn-LICENSE.txt](assets/fonts/Vazirmatn-LICENSE.txt) · [Lalezar-LICENSE.txt](assets/fonts/Lalezar-LICENSE.txt)).
