# 🌦 پوستر هواشناسی تلگرام (Weather Poster Telegram)

ابزار تولید و ارسال خودکار **پوستر اینفوگرافیک ۲۴ ساعتهٔ هواشناسی به زبان فارسی (RTL)** برای **هر شهری در ایران و جهان**، مبتنی بر داده‌های واقعی [Open-Meteo](https://open-meteo.com/) و ارسال به گروه یا کانال تلگرام با کیفیت قابل تنظیم.

> **بدون دادهٔ ساختگی:** اگر سرویس Open-Meteo در دسترس نباشد، هیچ پوستر جعلی تولید یا ارسال نمی‌شود.

---

## ✨ ویژگی‌ها

- **پشتیبانی کامل از هر شهر و منطقهٔ زمانی:** جستجوی زندهٔ شهرها از طریق Open-Meteo Geocoding، محاسبهٔ دقیق طلوع و غروب آفتاب بر اساس منطقهٔ زمانی خود شهر، و نام‌گذاری خودکار فایل خروجی.
- **کیفیت خروجی قابل تنظیم:** انتخاب بین ۴ سطح کیفیت آماده (`low`، `medium`، `high`، `ultra`) یا عرض دلخواه از ۶۰۰ تا ۶۰۰۰ پیکسل، همراه با امکان ذخیرهٔ فایل برداری `SVG`.
- **پنل وب مدرن و کامل (FastAPI):** تنظیم شهر، کیفیت، تم رنگی، واحدهای دما/باد، تست اتصال ربات تلگرام، کشف خودکار `chat_id`، ویرایشگر کپشن با پیش‌نمایش زنده، رندر و مشاهدهٔ آنلاین پوستر، ارسال آزمایشی و مدیریت آرشیو فایل‌ها.
- **حالت‌های مختلف ارسال تلگرام:** ارسال به‌صورت فایل بدون فشرده‌سازی (`sendDocument`)، عکس معمولی (`sendPhoto`) یا هر دو (`both`) + ارسال بی‌صدا و کپشن پویا با متغیرهای دما و وضعیت هوا.
- **معماری ماژولار و تمیز:** موتور تولید SVG مستقل از مرورگر (`src/poster-engine.mjs`) بدون `eval` یا DOM جعلی، اعتبارسنجی کامل تنظیمات با Pydantic v2، و ایزوله‌سازی کامل پایتون با `.venv`.

---

## 📋 پیش‌نیازها

- **Node.js** نسخهٔ `18` یا بالاتر (به همراه `npm`)
- **Python** نسخهٔ `3.10` یا بالاتر (به همراه ماژول `venv`)

---

## 🚀 نصب و راه‌اندازی سریع (با محیط مجازی `venv`)

### روش اول: اسکریپت خودکار (پیشنهادی)

```bash
bash scripts/setup.sh
```

این اسکریپت به‌صورت خودکار:
1. وابستگی‌های Node.js (`@resvg/resvg-js`) را نصب می‌کند.
2. محیط مجازی پایتون (`.venv`) را می‌سازد و پکیج‌های `requirements.txt` را داخل آن نصب می‌کند.
3. فایل‌های `config.json` و `.env` (با دسترسی محدود `600`) را از روی نمونه‌ها ایجاد می‌کند.

### روش دوم: نصب دستی مرحله‌به‌مرحله

```bash
# ۱. نصب وابستگی‌های Node.js
npm install

# ۲. ساخت و فعال‌سازی محیط مجازی پایتون (venv)
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# ۳. ایجاد فایل‌های تنظیمات
cp config.example.json config.json
cp .env.example .env
chmod 600 .env
```

---

## 🖥️ پیکربندی آسان با پنل وب

برای اجرای داشبورد مدیریت:

```bash
bash scripts/run-web.sh
```

سپس مرورگر را روی آدرس زیر باز کنید:

```text
http://127.0.0.1:8000
```

در پنل وب می‌توانید:
- **شهر و موقعیت:** هر شهری را جستجو کنید و نام فارسی/منطقهٔ نمایشی را ویرایش کنید.
- **کیفیت و ظاهر:** سطح کیفیت (از `1200×1600` تا `4800×6400` یا عرض دلخواه)، ذخیرهٔ SVG، تم رنگی (خودکار یا دستی)، تقویم (شمسی/میلادی)، واحد دما (`°C`/`°F`) و واحد باد (`km/h`/`m/s`/`mph`) را تنظیم کنید.
- **تلگرام و کپشن:** توکن ربات را تست کنید، لیست گروه‌ها/کانال‌ها را خودکار پیدا کنید، حالت ارسال (`document`/`photo`/`both`) و قالب کپشن را بچینید.
- **پیش‌نمایش و ارسال زنده:** پیش‌نمایش سریع بگیرید، رندر با کیفیت اصلی انجام دهید و مستقیم به تلگرام بفرستید.
- **زمان‌بندی و آرشیو:** کد آمادهٔ `Cron` و `Systemd` را کپی کنید و فایل‌های خروجی قبلی را ببینید یا حذف کنید.

---

## ⚙️ ساختار `config.json` و سطوح کیفیت

### سطوح کیفیت خروجی (`output.quality`)

| مقدار | ابعاد (پیکسل) | کاربرد پیشنهادی |
| :--- | :--- | :--- |
| `low` | `1200×1600` | پیش‌نمایش سریع و ارسال به‌صورت `photo` |
| `medium` | `2400×3200` | تعادل عالی بین حجم کم و خوانایی |
| `high` | `3600×4800` | کیفیت بالا و خوانا روی موبایل و دسکتاپ (پیش‌فرض) |
| `ultra` | `4800×6400` | حداکثر وضوح برای ارسال به‌صورت `document` |
| `custom` | `600` تا `6000` | عرض دلخواه از طریق فیلد `output.width` |

### متغیرهای قابل استفاده در `telegram.caption_template`

`{city}` · `{region}` · `{date}` · `{weekday}` · `{day}` · `{month}` · `{year}` · `{temp_min}` · `{temp_max}` · `{temp_avg}` · `{condition}` · `{precipitation}` · `{humidity}` · `{wind_max}` · `{sunrise}` · `{sunset}`

---

## ▶️ اجرای دستی (CLI)

```bash
# فقط ساخت پوستر (بر اساس config.json)
bash scripts/render-only.sh

# ساخت پوستر برای تاریخ و کیفیت مشخص
bash scripts/render-only.sh --date 2026-12-28 --quality medium

# ساخت پوستر با عرض دلخواه (مثلاً 2000 پیکسل)
bash scripts/render-only.sh --width 2000

# ساخت و ارسال روزانه به تلگرام
bash scripts/run-daily.sh
```

---

## ⏰ زمان‌بندی خودکار (Cron و Systemd)

در تب **«زمان‌بندی و آرشیو»** در پنل وب، دستور دقیق متناسب با مسیر پروژهٔ شما به‌صورت خودکار ساخته می‌شود. نمونهٔ Cron برای اجرای هر روز ساعت ۶ صبح به‌وقت تهران:

```cron
0 6 * * * cd /path/to/weather-poster-telegram && TZ=Asia/Tehran bash scripts/run-daily.sh >> output/cron.log 2>&1
```

---

## 🧪 اجرای تست‌ها

```bash
# تست موتور تولید پوستر (Node.js)
npm run test:node

# نصب وابستگی‌های تست پایتون (برای TestClient)
.venv/bin/pip install -r requirements-dev.txt

# تست تنظیمات و APIهای پنل وب (Python)
.venv/bin/python -m unittest discover -s tests -v
```

---

## 📁 ساختار پروژه

```text
weather-poster-telegram/
├── assets/fonts/           # فونت‌های Vazirmatn و Lalezar با فایل‌های مجوز SIL OFL
│   ├── Lalezar-LICENSE.txt
│   └── Vazirmatn-LICENSE.txt
├── output/                 # فایل‌های PNG/SVG تولیدشده (در git نادیده گرفته می‌شود)
│   └── .gitkeep
├── scripts/
│   ├── setup.sh            # راه‌اندازی خودکار (.venv + npm + config)
│   ├── run-web.sh          # اجرای پنل وب FastAPI
│   ├── render-only.sh      # رندر بدون ارسال
│   └── run-daily.sh        # رندر و ارسال روزانه (مناسب Cron/Systemd)
├── src/
│   ├── poster-engine.mjs   # موتور خالص تولید SVG و محاسبات هواشناسی
│   ├── render-poster.mjs   # رندر CLI با @resvg/resvg-js
│   ├── poster-auto.html    # صفحهٔ پیش‌نمایش محلی برای توسعه
│   ├── config_manager.py   # اعتبارسنجی تنظیمات (Pydantic) و قالب‌بندی کپشن
│   ├── telegram.py         # کلاینت تمیز Telegram Bot API
│   └── runner.py           # هماهنگ‌کنندهٔ رندر و ارسال
├── tests/                  # تست‌های واحد Node.js و Python
├── web/
│   ├── __init__.py
│   ├── app.py              # بک‌اند FastAPI پنل مدیریت
│   └── templates/index.html# رابط کاربری مدرن و فارسی (RTL)
├── .env.example
├── .gitattributes
├── .gitignore
├── config.example.json
├── LICENSE
├── package-lock.json
├── package.json
├── requirements-dev.txt
└── requirements.txt
```

---

## 🛠️ عیب‌یابی

- **خطای `Cannot find module '@resvg/resvg-js'`:** دستور `npm install` را در ریشهٔ پروژه اجرا کنید.
- **خطای دسترسی یا نبودن پکیج‌های پایتون:** از محیط مجازی `.venv` استفاده کنید (`bash scripts/setup.sh`).
- **چت یا گروه در «یافتن چت‌ها» نمایش داده نمی‌شود:** مطمئن شوید ربات به گروه/کانال اضافه شده و پس از آن حداقل یک پیام در گروه ارسال شده باشد.

---

## 📄 مجوزها

کد پروژه تحت مجوز **MIT** منتشر شده است ([LICENSE](LICENSE)). فونت‌های `Vazirmatn` و `Lalezar` تحت مجوز **SIL Open Font License 1.1** در مسیر `assets/fonts/` قرار دارند ([Vazirmatn-LICENSE.txt](assets/fonts/Vazirmatn-LICENSE.txt) و [Lalezar-LICENSE.txt](assets/fonts/Lalezar-LICENSE.txt)).
