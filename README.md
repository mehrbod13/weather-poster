<div align="center">

# Weather Poster

**تولید و ارسال خودکار پوستر اینفوگرافیک ۲۴ ساعتهٔ هواشناسی به زبان فارسی در تلگرام**

<p dir="rtl">مبتنی بر داده‌های واقعی <a href="https://open-meteo.com/"><bdi>Open-Meteo</bdi></a> · رندر برداری با <code dir="ltr">@resvg/resvg-js</code> · پنل مدیریت وب با <code dir="ltr">FastAPI</code></p>

![Version](https://img.shields.io/badge/version-2.2.0-0ea5e9?style=flat-square)
![Python](https://img.shields.io/badge/python-%3E%3D3.10-3776ab?style=flat-square)
![Node](https://img.shields.io/badge/node-%3E%3D18-339933?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-10b981?style=flat-square)

<p dir="rtl"><a href="#پیش‌نمایش">پیش‌نمایش</a> · <a href="#ویژگی‌ها">ویژگی‌ها</a> · <a href="#نصب">نصب</a> · <a href="#اجرا">اجرا</a> · <a href="#پیکربندی">پیکربندی</a> · <a href="#ساختار-پروژه">ساختار پروژه</a></p>

</div>

---

<div dir="rtl" align="right">

## پیش‌نمایش

### نمونهٔ پوسترها

</div>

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

<div dir="rtl" align="right">

### پنل مدیریت وب

</div>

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

<div dir="rtl" align="right">

## ویژگی‌ها

<table dir="rtl" width="100%">
  <thead>
    <tr>
      <th dir="rtl" align="right">قابلیت</th>
      <th dir="rtl" align="right">توضیح</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td dir="rtl" align="right"><strong>هر شهر و منطقهٔ زمانی</strong></td>
      <td dir="rtl" align="right">جستجوی زنده با <code dir="ltr">Open-Meteo Geocoding</code> و محاسبهٔ دقیق طلوع، غروب و ساعت محلی</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><strong>بدون دادهٔ ساختگی</strong></td>
      <td dir="rtl" align="right">در صورت در دسترس نبودن <code dir="ltr">Open-Meteo</code>، هیچ پوستر جعلی تولید یا ارسال نمی‌شود</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><strong>کیفیت انعطاف‌پذیر</strong></td>
      <td dir="rtl" align="right">۴ سطح آماده (<code dir="ltr">1200px</code> تا <code dir="ltr">4800px</code>) یا عرض دلخواه (<code dir="ltr">600</code> تا <code dir="ltr">6000</code>) همراه با ذخیرهٔ <code dir="ltr">SVG</code></td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><strong>پنل وب واکنش‌گرا</strong></td>
      <td dir="rtl" align="right">تنظیم شهر، ظاهر، واحدها، تست ربات، یافتن خودکار <code dir="ltr">chat_id</code>، کپشن، پیش‌نمایش و گالری</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><strong>ارسال هوشمند تلگرام</strong></td>
      <td dir="rtl" align="right">پشتیبانی از حالت‌های <code dir="ltr">document</code>، <code dir="ltr">photo</code> و <code dir="ltr">both</code> همراه با ارسال بی‌صدا و کپشن پویا</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><strong>امنیت و پایداری</strong></td>
      <td dir="rtl" align="right">نوشتن اتمی فایل <code dir="ltr">.env</code> با دسترسی <code dir="ltr">0600</code>، اعتبارسنجی مسیرها و محافظت <code dir="ltr">Host / Origin / CSRF</code></td>
    </tr>
  </tbody>
</table>

---

## نصب

<p dir="rtl">پیش‌نیازها: <code dir="ltr">Node.js &gt;= 18</code> و <code dir="ltr">Python &gt;= 3.10</code> (به همراه ماژول <code dir="ltr">venv</code>).</p>

### ۱. نصب سریع (پیشنهادی)

<p dir="rtl">اسکریپت نصب به‌صورت خودکار پیش‌نیازها را بررسی می‌کند، وابستگی‌های <code dir="ltr">Node.js</code> و محیط <code dir="ltr">.venv</code> را می‌سازد و فایل‌های <code dir="ltr">config.json</code> و <code dir="ltr">.env</code> (با دسترسی <code dir="ltr">600</code>) را آماده می‌کند:</p>

</div>

<div dir="ltr" align="left">

```bash
bash scripts/setup.sh
```

</div>

<div dir="rtl" align="right">

### ۲. نصب دستی

</div>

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

<div dir="rtl" align="right">

## اجرا

### پنل وب (پیشنهادی)

</div>

<div dir="ltr" align="left">

```bash
bash scripts/run-web.sh
```

</div>

<div dir="rtl" align="right">

<p dir="rtl">سپس آدرس <code dir="ltr">http://127.0.0.1:8000</code> را در مرورگر باز کنید. در صورت نبودن پیش‌نیاز رندر، پنل به‌صورت خودکار از طریق مودال راهنمای نصب را نمایش می‌دهد.</p>

### خط فرمان (CLI)

</div>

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

<div dir="rtl" align="right">

### زمان‌بندی روزانه (Cron)

<p dir="rtl">دستور دقیق متناسب با مسیر پروژه در تب <strong>زمان‌بندی</strong> پنل وب ساخته می‌شود. نمونهٔ روزانه ساعت ۶ صبح به وقت تهران:</p>

</div>

<div dir="ltr" align="left">

```cron
0 6 * * * cd '/path/to/weather-poster' && TZ='Asia/Tehran' bash scripts/run-daily.sh >> output/cron.log 2>&1
```

</div>

---

<div dir="rtl" align="right">

## پیکربندی

### سطوح کیفیت (<code dir="ltr">output.quality</code>)

<table dir="rtl" width="100%">
  <thead>
    <tr>
      <th dir="rtl" align="right">مقدار</th>
      <th dir="rtl" align="right">ابعاد (px)</th>
      <th dir="rtl" align="right">کاربرد</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td dir="rtl" align="right"><code dir="ltr">low</code></td>
      <td dir="rtl" align="right"><code dir="ltr">1200×1600</code></td>
      <td dir="rtl" align="right">پیش‌نمایش سریع</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><code dir="ltr">medium</code></td>
      <td dir="rtl" align="right"><code dir="ltr">2400×3200</code></td>
      <td dir="rtl" align="right">تعادل حجم و وضوح</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><code dir="ltr">high</code></td>
      <td dir="rtl" align="right"><code dir="ltr">3600×4800</code></td>
      <td dir="rtl" align="right">پیش‌فرض برای موبایل و دسکتاپ</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><code dir="ltr">ultra</code></td>
      <td dir="rtl" align="right"><code dir="ltr">4800×6400</code></td>
      <td dir="rtl" align="right">حداکثر وضوح (<code dir="ltr">document</code>)</td>
    </tr>
    <tr>
      <td dir="rtl" align="right"><code dir="ltr">custom</code></td>
      <td dir="rtl" align="right"><code dir="ltr">600–6000</code></td>
      <td dir="rtl" align="right">عرض دلخواه با <code dir="ltr">output.width</code></td>
    </tr>
  </tbody>
</table>

### متغیرهای کپشن (<code dir="ltr">telegram.caption_template</code>)

</div>

<div dir="ltr" align="left">

`{city}` · `{region}` · `{date}` · `{weekday}` · `{day}` · `{month}` · `{year}` · `{temp_min}` · `{temp_max}` · `{temp_avg}` · `{condition}` · `{precipitation}` · `{humidity}` · `{wind_max}` · `{sunrise}` · `{sunset}`

</div>

<div dir="rtl" align="right">

<blockquote dir="rtl">
در صورت اجرای پنل روی آدرس غیرمحلی (<code dir="ltr">WEB_HOST=0.0.0.0</code>)، متغیر <code dir="ltr">DASHBOARD_TOKEN</code> را تنظیم کنید تا مسیرهای <code dir="ltr">/api/*</code> با هدر <code dir="ltr">Authorization: Bearer &lt;token&gt;</code> محافظت شوند.
</blockquote>

---

## تست‌ها

</div>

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

<div dir="rtl" align="right">

## ساختار پروژه

</div>

<div dir="ltr" align="left">

```text
weather-poster/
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
│   ├── app.py               # FastAPI app factory & entrypoint
│   ├── middleware.py        # Host allowlist, CSRF & optional auth
│   ├── schemas.py           # Pydantic request payload schemas
│   ├── controllers/         # Thin HTTP route handlers (APIRouter)
│   ├── services/            # Business logic & external integrations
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

<div dir="rtl" align="right">

## مجوزها

<p dir="rtl">کد پروژه تحت مجوز <code dir="ltr">MIT</code> منتشر شده است (<a href="LICENSE">LICENSE</a>). فونت‌های <code dir="ltr">Vazirmatn</code> و <code dir="ltr">Lalezar</code> تحت مجوز <code dir="ltr">SIL Open Font License 1.1</code> هستند (<a href="assets/fonts/Vazirmatn-LICENSE.txt">Vazirmatn-LICENSE.txt</a> · <a href="assets/fonts/Lalezar-LICENSE.txt">Lalezar-LICENSE.txt</a>).</p>

</div>
