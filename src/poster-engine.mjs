/**
 * Core Persian (RTL) Weather Infographic Poster Engine.
 * Pure ES module: no DOM dependencies; Tehran is used only as the default fallback when no city/timezone is supplied.
 */

export const QUALITY_PRESETS = Object.freeze({
  low: 1200,
  medium: 2400,
  high: 3600,
  ultra: 4800,
});

export const DEFAULT_CONFIG = Object.freeze({
  city: {
    name_fa: 'تهران',
    name_en: 'Tehran',
    slug: 'tehran',
    region_fa: 'تهران',
    country_fa: 'ایران',
    latitude: 35.6892,
    longitude: 51.389,
    timezone: 'Asia/Tehran',
  },
  output: {
    quality: 'high',
    width: 3600,
    save_svg: false,
    filename_template: 'weather-{slug}-{date}.png',
  },
  poster: {
    theme: 'auto',
    calendar: 'jalali',
    temperature_unit: 'celsius',
    wind_unit: 'kmh',
    show_headline: true,
    custom_headline: '',
    show_footer_source: true,
  },
  network: {
    timeout_seconds: 30,
    retries: 3,
    retry_delay_seconds: 10,
  },
});

export const THEMES = Object.freeze({
  clear: ['#14507a', '#0d3b45', '#ffc56b'],
  partly: ['#12455f', '#0a333d', '#f6c577'],
  cloud: ['#0b2e42', '#072530', '#f2c172'],
  fog: ['#324b57', '#102c35', '#ecd8a8'],
  rain: ['#0a2540', '#062430', '#72dbe6'],
  snow: ['#35536f', '#143040', '#d9f0ff'],
  storm: ['#21183d', '#0b1a2b', '#ffd25a'],
});

export const LINES = Object.freeze({
  storm: [
    'آسمون قاطی کرده!',
    'رعدوبرق داریم، بمون خونه',
    'امروز آسمون اعصاب نداره',
    'هوا طوفانیه، بیرون نرو',
    'آسمون زده تو فاز اکشن',
  ],
  snow: [
    'برف اومد، ذوق کن!',
    'آدم‌برفی یادت نره',
    'یواش برو، لیز نخوری!',
    'چایی بذار، برف داره میاد',
    '{city} سفیدپوش شد رفت',
  ],
  heavy: [
    'امروز دوش مجانیه!',
    'چتر چیه؟ قایق بیار!',
    'آسمون شیر آبو باز گذاشته',
    'چکمه بپوش، شوخی نداره',
    'بارون حسابی در راهه، خیس نشی!',
  ],
  rain: [
    'از {t} خیس می‌شی، گفته باشم!',
    'چتر یادت نره، {t} بارون داریم',
    'رخت‌ها رو تا {t} جمع کن!',
    '{t} آسمون شروع می‌کنه',
    'موهاتو صاف نکن، {t} بارونه',
    '{t} وقتِ چایی و بارونه',
    'ماشینو نشور، {t} بارون میاد',
    'بارون گفته {t} می‌رسم',
  ],
  maybe: [
    'شاید بباره، شایدم سرکاریه',
    'آسمون هنوز دودله',
    'چتر ببر، ضایع نشی',
    'ابرا دارن پچ‌پچ می‌کنن',
    'بارون: میام… نمیام… میام',
  ],
  fog: [
    'مه اومده، {city} غیب شد!',
    'عینکت کثیف نیست، مه‌ه!',
    'یواش برون، هیچی پیدا نیست',
    'امروز شهر رو حالت محوه',
    'حال‌وهوا مه‌آلود و سینماییه',
  ],
  hot: [
    'پختیم!',
    'کولر، رفیق امروزته',
    'آب بخور، نه یه لیوان‌ها!',
    'آفتاب امروز شوخی نداره',
    'هندونه رو بنداز تو یخچال',
  ],
  cold: [
    'یخ نزنی!',
    'کلاه بذار، قهرمان‌بازی نکن',
    'آش داغ لازم شدیم',
    'از زیر پتو درنیا',
    'دماغت قرمز می‌شه، حاضر باش',
  ],
  windy: [
    'باد می‌خواد ببرتت!',
    'کلاهتو سفت بچسب',
    'امروز مدل مو تعطیله',
    'رختا رو بپا، پرواز نکنن',
    'درختا دارن می‌رقصن',
  ],
  sunny: [
    'آفتاب شد، جشن بگیریم!',
    'بزن بیرون، حیفه!',
    'خورشید امروز سرحاله',
    'رختا رو بشور، وقتشه',
    'هوای پیاده‌روی و گشت‌وگذاره',
    'امروز بهونه نداری، پاشو!',
    '{city} و آفتاب؟ عکس بگیر!',
    'دوچرخه‌تو از انباری درآر',
  ],
  cloudy: [
    'ابریه، ولی حالت آفتابی!',
    'خورشید مرخصی گرفته',
    'هوا جون می‌ده واسه چایی',
    'آسمون رو حالت خاکستریه',
    'هوای دونفره‌ست، گفته باشم',
    'ابرا امروز لنگر انداختن',
    'نه داغ، نه خیس، ردیفه',
    'خورشید پشت ابرا قایم شده',
  ],
});

const ok = (v) => v !== null && v !== undefined && v !== '' && typeof v !== 'boolean' && !Array.isArray(v) && Number.isFinite(+v);
export const fa = (v) =>
  String(v)
    .replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d])
    .replace('.', '٫');
const num = (v, d = 0) => (ok(v) ? '\u200E' + fa(Number((+v).toFixed(d))) : '—');
export const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const hm = (h) => {
  const m = ((Math.round(h * 60) % 1440) + 1440) % 1440;
  return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
};

export function slugifyCity(city) {
  const raw = (city?.slug || city?.name_en || city?.name_fa || 'city').toString().trim().toLowerCase();
  const ascii = raw
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
  return ascii || 'city';
}

export function resolveWidth(outputCfg = {}, cliWidth = null, cliQuality = null) {
  if (cliWidth !== null && cliWidth !== undefined && Number.isFinite(Number(cliWidth))) {
    return Math.min(6000, Math.max(600, Math.round(Number(cliWidth))));
  }
  const q = (cliQuality || outputCfg.quality || 'high').toLowerCase();
  if (q !== 'custom' && QUALITY_PRESETS[q]) {
    return QUALITY_PRESETS[q];
  }
  const w = Number(outputCfg.width || QUALITY_PRESETS.high);
  return Math.min(6000, Math.max(600, Math.round(Number.isFinite(w) ? w : QUALITY_PRESETS.high)));
}

export function mergeConfig(userCfg = {}) {
  return {
    city: { ...DEFAULT_CONFIG.city, ...(userCfg.city || {}) },
    output: { ...DEFAULT_CONFIG.output, ...(userCfg.output || {}) },
    poster: { ...DEFAULT_CONFIG.poster, ...(userCfg.poster || {}) },
    network: { ...DEFAULT_CONFIG.network, ...(userCfg.network || {}) },
  };
}

/**
 * Format today's date (YYYY-MM-DD) in any IANA timezone.
 */
export function formatLocalDate(timezone = 'Asia/Tehran', dateObj = new Date()) {
  try {
    return new Intl.DateTimeFormat('en-CA', { timeZone: timezone }).format(dateObj);
  } catch {
    return new Intl.DateTimeFormat('en-CA', { timeZone: 'UTC' }).format(dateObj);
  }
}

/**
 * Compute UTC offset in minutes for a given date & IANA timezone.
 */
export function getTimezoneOffsetMinutes(timezone = 'Asia/Tehran', dateStr = null) {
  const probe = dateStr ? new Date(`${dateStr}T12:00:00Z`) : new Date();
  try {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false,
    }).formatToParts(probe);
    const map = Object.fromEntries(parts.map((p) => [p.type, p.value]));
    const h = map.hour === '24' ? '00' : map.hour;
    const tzAsUtc = Date.UTC(+map.year, +map.month - 1, +map.day, +h, +map.minute, +map.second);
    return Math.round((tzAsUtc - probe.getTime()) / 60000);
  } catch {
    return 0;
  }
}

/**
 * NOAA solar calculation fallback with dynamic timezone offset.
 */
export function sunTimes(date, lat, lon, timezone = 'Asia/Tehran') {
  const d = new Date(`${date}T12:00:00Z`);
  const doy = Math.floor((d - Date.UTC(d.getUTCFullYear(), 0, 0)) / 864e5);
  const g = ((2 * Math.PI) / 365) * (doy - 1);
  const R = Math.PI / 180;
  const eq =
    229.18 *
    (0.000075 +
      0.001868 * Math.cos(g) -
      0.032077 * Math.sin(g) -
      0.014615 * Math.cos(2 * g) -
      0.040849 * Math.sin(2 * g));
  const dec =
    0.006918 -
    0.399912 * Math.cos(g) +
    0.070257 * Math.sin(g) -
    0.006758 * Math.cos(2 * g) +
    0.000907 * Math.sin(2 * g) -
    0.002697 * Math.cos(3 * g) +
    0.00148 * Math.sin(3 * g);
  const cosHa = Math.cos(90.833 * R) / (Math.cos(lat * R) * Math.cos(dec)) - Math.tan(lat * R) * Math.tan(dec);
  if (cosHa < -1 || cosHa > 1 || !Number.isFinite(cosHa)) {
    // Polar day/night safe fallback
    return { rise: 6.0, set: 18.0, polar: true };
  }
  const ha = Math.acos(cosHa) / R;
  const tzOffsetMin = getTimezoneOffsetMinutes(timezone, date);
  const local = (a) => (720 - 4 * (lon + a) - eq + tzOffsetMin) / 60;
  return { rise: local(ha), set: local(-ha), polar: false };
}

function parseIsoHour(isoStr) {
  if (!isoStr || typeof isoStr !== 'string') return null;
  const m = isoStr.match(/T(\d{2}):(\d{2})/);
  if (!m) return null;
  return Number(m[1]) + Number(m[2]) / 60;
}

export function formatCalendarParts(dateObj, timezone = 'Asia/Tehran', calendar = 'jalali') {
  const locale = calendar === 'gregorian' ? 'fa-IR-u-ca-gregory' : 'fa-IR-u-ca-persian';
  let parts;
  try {
    parts = new Intl.DateTimeFormat(locale, {
      timeZone: timezone,
      weekday: 'long',
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    }).formatToParts(dateObj);
  } catch {
    throw new Error(`Invalid timezone: ${timezone}`);
  }
  return Object.fromEntries(parts.map((p) => [p.type, p.value]));
}

export function kind(c) {
  if (!ok(c)) return ['cloud', 'نامشخص'];
  if (c == 0) return ['clear', 'آفتابی'];
  if (c <= 2) return ['partly', 'نیمه‌ابری'];
  if (c == 3) return ['cloud', 'ابری'];
  if (c <= 48) return ['fog', 'مه‌آلود'];
  if (c <= 67) return ['rain', 'بارانی'];
  if (c <= 77) return ['snow', 'برفی'];
  if (c <= 82) return ['rain', 'رگباری'];
  if (c <= 86) return ['snow', 'برفی'];
  return ['storm', 'توفانی'];
}

function convertTemp(c, unit = 'celsius') {
  if (!ok(c)) return null;
  return unit === 'fahrenheit' ? (c * 9) / 5 + 32 : c;
}

function convertWind(kmh, unit = 'kmh') {
  if (!ok(kmh)) return null;
  if (unit === 'ms') return kmh / 3.6;
  if (unit === 'mph') return kmh * 0.621371;
  return kmh;
}

function windUnitLabels(unit = 'kmh') {
  if (unit === 'ms') return { short: 'm/s', fa: 'متر بر ثانیه' };
  if (unit === 'mph') return { short: 'mph', fa: 'مایل بر ساعت' };
  return { short: 'km/h', fa: 'کیلومتر بر ساعت' };
}

/**
 * Fetch real hourly + daily sunrise/sunset weather data from Open-Meteo.
 */
export async function fetchWeatherData(city, date, networkCfg = {}) {
  const rawTimeout = Number(networkCfg.timeout_seconds);
  const rawRetries = Number(networkCfg.retries);
  const rawDelay = Number(networkCfg.retry_delay_seconds);
  const timeoutMs = Math.max(5, Number.isFinite(rawTimeout) ? rawTimeout : 30) * 1000;
  const retries = Math.max(1, Number.isFinite(rawRetries) ? Math.floor(rawRetries) : 3);
  const retryDelayMs = Math.max(1, Number.isFinite(rawDelay) ? rawDelay : 10) * 1000;
  const tz = city.timezone || 'Asia/Tehran';

  const url =
    `https://api.open-meteo.com/v1/forecast?latitude=${encodeURIComponent(city.latitude)}` +
    `&longitude=${encodeURIComponent(city.longitude)}` +
    '&hourly=temperature_2m,relative_humidity_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m,uv_index' +
    '&daily=sunrise,sunset' +
    `&timezone=${encodeURIComponent(tz)}` +
    `&start_date=${encodeURIComponent(date)}&end_date=${encodeURIComponent(date)}`;

  let lastErr = null;
  for (let attempt = 1; attempt <= retries; attempt++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await fetch(url, { signal: controller.signal });
      if (!res.ok) throw new Error(`Open-Meteo HTTP ${res.status}`);
      const json = await res.json();
      const q = json.hourly;
      if (!q || !Array.isArray(q.time)) throw new Error('Invalid response from Open-Meteo');
      const hours = q.time.map((t, i) => ({
        h: +t.slice(11, 13),
        t: q.temperature_2m?.[i],
        rh: q.relative_humidity_2m?.[i],
        pop: q.precipitation_probability?.[i],
        mm: q.precipitation?.[i],
        code: q.weather_code?.[i],
        wind: q.wind_speed_10m?.[i],
        uv: q.uv_index?.[i],
      }));
      if (!hours.some((x) => ok(x.t))) throw new Error('No temperature data found in Open-Meteo for this date');
      const sunrise = parseIsoHour(json.daily?.sunrise?.[0]);
      const sunset = parseIsoHour(json.daily?.sunset?.[0]);
      return {
        city: city.name_fa || city.name_en || 'شهر',
        region: city.region_fa || city.country_fa || '',
        lat: Number(city.latitude),
        lon: Number(city.longitude),
        timezone: tz,
        date,
        hours,
        sunrise,
        sunset,
        source: 'Open-Meteo.com · خروجی مدل عددی',
      };
    } catch (err) {
      lastErr = err;
      if (attempt < retries) {
        await new Promise((r) => setTimeout(r, retryDelayMs * attempt));
      }
    } finally {
      clearTimeout(timer);
    }
  }
  throw lastErr || new Error('Failed to fetch weather data from Open-Meteo');
}

/* ===== Geometry & SVG Helpers ===== */
const CX = 600;
const CY = 810;
const polar = (a, r) => [CX + r * Math.sin((a * Math.PI) / 180), CY - r * Math.cos((a * Math.PI) / 180)];
const P = (h, r) => polar(h * 15, r);
const arc = (a, b, r) => `M${P(a, r)}A${r} ${r} 0 ${b - a > 12 ? 1 : 0} 1 ${P(b, r)}`;
const T = (x, y, s, size, fill = '#fff', weight = 500, font = 'VZ', anchor = 'middle') =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-weight="${weight}" text-anchor="${anchor}" class="${font}">${s}</text>`;

function icon(type, night) {
  const orb = night
    ? '<path d="M3-14a14 14 0 1 0 12 21A12 12 0 0 1 3-14z" fill="#cbd8f7"/>'
    : '<circle r="9" fill="#ffc45e"/><circle r="15" fill="none" stroke="#ffc45e" stroke-width="3" stroke-dasharray="3 8.8" stroke-linecap="round"/>';
  const path = 'M-15 9H12a9 9 0 0 0 0-18 12 12 0 0 0-22-1 10 10 0 0 0-5 19z';
  const cloud = `<path d="${path}" transform="translate(4 -3)" fill="#7799a3" opacity=".65"/><path d="${path}" fill="#e6f0f1"/>`;
  const up = `<g transform="translate(0 -5)">${cloud}</g>`;
  return {
    clear: orb,
    cloud,
    partly: `<g transform="translate(7 -8) scale(.8)">${orb}</g>${cloud}`,
    fog: up + '<path d="M-16 10H10M-9 16H16M-13 22H7" stroke="#cfe0e0" stroke-width="3" stroke-linecap="round"/>',
    rain: up + '<path d="M-7 11l-3 8M2 11l-3 8M11 11l-3 8" stroke="#55cbe0" stroke-width="3.5" stroke-linecap="round"/>',
    snow: up + '<path d="M-9 14h.1M1 19h.1M11 14h.1" stroke="#fff" stroke-width="5" stroke-linecap="round"/>',
    storm: up + '<path d="M0 3l-8 11h7l-3 10 12-14H1l3-7z" fill="#ffd25a"/>',
  }[type];
}

function tempPath(hours, radius) {
  const slope = (i) => {
    const v = hours[i].t;
    const a = hours[i - 1]?.t;
    const b = hours[i + 1]?.t;
    if (!ok(a)) return ok(b) ? b - v : 0;
    if (!ok(b)) return v - a;
    return (v - a) * (b - v) <= 0 ? 0 : (2 * (v - a) * (b - v)) / (b - a);
  };
  let out = '';
  for (let i = 0; i < 23; i++) {
    const a = hours[i].t;
    const b = hours[i + 1].t;
    if (!ok(a) || !ok(b)) continue;
    const m = slope(i);
    const n = slope(i + 1);
    for (let k = 0; k <= 12; k++) {
      const u = k / 12;
      const u2 = u * u;
      const u3 = u2 * u;
      const v = (2 * u3 - 3 * u2 + 1) * a + (u3 - 2 * u2 + u) * m + (-2 * u3 + 3 * u2) * b + (u3 - u2) * n;
      out += (k || (i && ok(hours[i - 1].t)) ? 'L' : 'M') + P(i + u, radius(v));
    }
  }
  return out;
}

/**
 * Build the complete inner SVG markup and structured weather metadata.
 */
export function buildPosterSvg(data, posterCfg = {}, options = {}) {
  const cfg = { ...DEFAULT_CONFIG.poster, ...posterCfg };
  const phraseOffset = Number(options.phraseOffset || 0);
  const fontCSS = options.fontCSS || '';
  const nowDate = options.now instanceof Date ? options.now : new Date();
  const tz = data.timezone || 'Asia/Tehran';
  const tempUnit = cfg.temperature_unit === 'fahrenheit' ? 'fahrenheit' : 'celsius';
  const windUnit = ['ms', 'mph'].includes(cfg.wind_unit) ? cfg.wind_unit : 'kmh';
  const windMeta = windUnitLabels(windUnit);

  const deg = (cVal) => {
    const v = convertTemp(cVal, tempUnit);
    return ok(v) ? '\u200E' + fa(Math.round(v)) + '°' : '—';
  };
  const windNum = (kmhVal) => num(convertWind(kmhVal, windUnit), windUnit === 'ms' ? 1 : 0);

  const hours = Array.from({ length: 24 }, (_, h) => data.hours.find((x) => +x.h === h) || { h });
  const get = (k) => hours.map((x) => x[k]).filter(ok).map(Number);
  const avg = (a) => (a.length ? a.reduce((s, v) => s + v, 0) / a.length : null);
  const top = (a) => (a.length ? Math.max(...a) : null);

  const temps = get('t');
  if (!temps.length) throw new Error('No temperature data available to render');
  const lo = Math.min(...temps);
  const hi = Math.max(...temps);
  const avgTemp = avg(temps);

  const mm = get('mm');
  const totalMm = mm.length ? mm.reduce((a, b) => a + b, 0) : null;
  const codes = get('code');
  const countKind = (c) => codes.filter((x) => kind(x)[0] === kind(c)[0]).length;
  const mainCode =
    totalMm >= 1 && codes.some((c) => c >= 51)
      ? top(codes)
      : [...codes].sort((a, b) => countKind(b) - countKind(a))[0];

  const [detectedType, label] = kind(mainCode);
  const activeType = cfg.theme && cfg.theme !== 'auto' && THEMES[cfg.theme] ? cfg.theme : detectedType;
  const [sky1, sky2, accent] = THEMES[activeType];

  const fallbackSun = sunTimes(data.date, data.lat, data.lon, tz);
  const rise = ok(data.sunrise) ? data.sunrise : fallbackSun.rise;
  const set = ok(data.sunset) ? data.sunset : fallbackSun.set;
  const night = (h) => h < rise || h > set;

  const step = [1, 2, 5, 10, 20].find((s) => (hi - lo) / s <= 4) || 20;
  const minScale = Math.floor(lo / step) * step;
  const maxScale = Math.max(Math.ceil(hi / step) * step, minScale + step);
  const radius = (t) => 268 + ((t - minScale) / (maxScale - minScale)) * 90;

  // Headline selection
  const wet = hours.find((x) => x.pop >= 50 || x.mm >= 0.1);
  const foggy = codes.filter((c) => kind(c)[0] === 'fog').length >= 4;
  const extra = [
    foggy && 'fog',
    hi >= 30 && 'hot',
    lo <= 3 && 'cold',
    top(get('wind')) >= 30 && 'windy',
  ].filter(Boolean);
  const first = codes.some((c) => c >= 95)
    ? 'storm'
    : codes.some((c) => kind(c)[0] === 'snow')
      ? 'snow'
      : totalMm >= 10
        ? 'heavy'
        : wet
          ? 'rain'
          : top(get('pop')) >= 30
            ? 'maybe'
            : null;
  const groups = first
    ? [first, ...extra]
    : extra.length
      ? extra
      : [['clear', 'partly'].includes(detectedType) ? 'sunny' : 'cloudy'];
  const pool = groups.flatMap((g) => LINES[g]);
  const when = wet
    ? wet.h === 0
      ? 'نیمه‌شب'
      : `ساعت <tspan class="VZ" font-weight="800">${fa(wet.h)}</tspan>`
    : '';
  const dayIndex = Math.floor(Date.parse(data.date) / 864e5);
  const baseIdx = Number.isFinite(dayIndex) ? dayIndex : 0;
  const safeOffset = Number.isFinite(Number(phraseOffset)) ? Math.trunc(Number(phraseOffset)) : 0;
  const poolIdx = (((baseIdx + safeOffset) % pool.length) + pool.length) % pool.length;
  const autoHeadline = pool[poolIdx]
    .replace('{t}', when)
    .replace('{city}', esc(data.city));
  const headline = cfg.custom_headline?.trim() ? esc(cfg.custom_headline.trim()) : autoHeadline;

  // Date & report time in city's own timezone
  const targetNoon = new Date(`${data.date}T12:00:00Z`);
  const day = formatCalendarParts(targetNoon, tz, cfg.calendar);
  const nowParts = formatCalendarParts(nowDate, tz, cfg.calendar);
  let timeNow;
  try {
    timeNow = new Intl.DateTimeFormat('fa-IR', {
      timeZone: tz,
      hour: '2-digit',
      minute: '2-digit',
    }).format(nowDate);
  } catch {
    throw new Error(`Invalid timezone: ${tz}`);
  }

  // Dynamically size long city names so they never collide with the date header
  const cityLen = [...String(data.city || '')].length;
  const cityFontSize = cityLen <= 6 ? 165 : cityLen <= 10 ? 132 : cityLen <= 14 ? 108 : 88;
  const subtitleText = data.region
    ? `یک شبانه‌روز زیر آسمان ${esc(data.region)}`
    : `گزارش ۲۴ ساعته هواشناسی ${esc(data.city)}`;

  let s = `<style>
    .VZ{font-family:Vazirmatn,Tahoma}.LZ{font-family:Lalezar,Vazirmatn,Tahoma}</style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${sky1}"/><stop offset="1" stop-color="${sky2}"/></linearGradient>
    <radialGradient id="glow"><stop stop-color="#2d8c82" stop-opacity=".7"/><stop offset="1" stop-color="#2d8c82" stop-opacity="0"/></radialGradient>
    <radialGradient id="temp" gradientUnits="userSpaceOnUse" cx="${CX}" cy="${CY}" r="358">
      <stop offset=".749" stop-color="#63cdf2"/><stop offset=".874" stop-color="#b3df96"/><stop offset="1" stop-color="#ff905a"/></radialGradient>
  </defs>
  <rect width="1200" height="1600" fill="url(#bg)"/>
  <circle cx="${CX}" cy="${CY}" r="580" fill="url(#glow)"/>`;

  // Atmospheric particles
  let seed = +data.date.replace(/-/g, '') || 123456;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 80; i++) {
    const x = rnd() * 1200;
    const y = rnd() * 265;
    s +=
      activeType === 'rain' || activeType === 'storm'
        ? `<path d="M${x} ${y}l-6 16" stroke="#8fdce8" stroke-opacity=".2" stroke-width="2"/>`
        : `<circle cx="${x}" cy="${y}" r="${0.7 + rnd() * (activeType === 'snow' ? 3 : 1.5)}" fill="#fff" opacity="${0.1 + rnd() * 0.4}"/>`;
  }

  /* Header */
  s += T(1145, 165, esc(data.city), cityFontSize, '#fbf2dc', 400, 'LZ', 'start');
  s += T(1140, 228, subtitleText, 24, '#b8ded4', 300, 'VZ', 'start');
  s += T(58, 95, `${day.weekday} ${day.day} ${day.month}`, 42, '#fbf2dc', 800, 'VZ', 'end');
  s += T(58, 145, day.year, 34, accent, 800, 'VZ', 'end');
  s += T(
    58,
    190,
    `تهیهٔ گزارش: ${nowParts.day} ${nowParts.month} ${nowParts.year}، ساعت ${timeNow} به‌وقت محلی`,
    17,
    '#b8ded4',
    300,
    'VZ',
    'end'
  );

  /* Day/Night Ring */
  s += `<path d="${arc(set, rise + 24, 521)}" fill="none" stroke="#172a4a" stroke-width="48"/>
        <path d="${arc(rise, set, 521)}" fill="none" stroke="#f4bd69" stroke-width="48"/>`;
  [368, 497, 545].forEach(
    (r) => (s += `<circle cx="${CX}" cy="${CY}" r="${r}" fill="none" stroke="#fff" stroke-opacity=".13"/>`)
  );
  [rise, set].forEach((h) => (s += `<path d="M${P(h, 497)}L${P(h, 545)}" stroke="#fff" stroke-width="3"/>`));

  /* Temperature Scale Rings */
  for (let v = minScale; v <= maxScale; v += step) {
    s += `<circle cx="${CX}" cy="${CY}" r="${radius(v)}" fill="none" stroke="#fff" stroke-opacity=".11" stroke-dasharray="2 6"/>`;
    if (v === minScale || v === maxScale) {
      const [x, y] = P(23.5, radius(v));
      s += T(x, y + 4, deg(v), 12, '#a9cbc6');
    }
  }

  /* Hourly Radial Data */
  hours.forEach((p) => {
    const h = p.h;
    const [hx, hy] = P(h, 521);
    const [ix, iy] = P(h, 463);
    const [tx, ty] = P(h, 411);
    const [px, py] = P(h, 228);
    s += `<path d="M${P(h + 0.5, 376)}L${P(h + 0.5, 494)}" stroke="#fff" stroke-opacity=".09"/>`;
    const edge = Math.min(Math.abs(h - rise), Math.abs(h - set)) < 0.25;
    if (edge) s += `<circle cx="${hx}" cy="${hy}" r="20" fill="#fbf2dc"/>`;
    s += T(hx, hy + 8, fa(String(h).padStart(2, '0')), 23, edge || !night(h) ? '#3b270c' : '#e3ebff', 800);
    if (ok(p.t)) {
      s += `<g transform="translate(${ix} ${iy})">${icon(kind(p.code)[0], night(h))}</g>`;
      s += T(tx, ty + 4, deg(p.t), 27, +p.t === hi ? '#ffa46f' : +p.t === lo ? '#79d5f7' : '#fff', 800);
      s += T(tx, ty + 23, `≋ ${windNum(p.wind)}`, 13, '#a9cbc6');
    } else {
      s += T(tx, ty, 'بدون داده', 11, '#ffb4a4');
    }

    if (p.pop > 0) {
      const q = Math.min(100, +p.pop) / 100;
      s += `<path d="${arc(h - 0.36, h + 0.36, 180)}" fill="none" stroke="#49c6d6" stroke-width="${3 + q * 15}" opacity="${0.4 + q * 0.6}"/>`;
      s += `<rect x="${px - 25}" y="${py - 14}" width="50" height="28" rx="14" fill="${q >= 0.5 ? '#137b91' : '#08303b'}" stroke="#55cbd6" stroke-opacity="${0.45 + q * 0.55}" stroke-width="1.5"/>`;
      s += T(px, py + 5, num(p.pop) + '٪', 14, '#d2fbfd', 800);
    } else {
      s += `<circle cx="${px}" cy="${py}" r="3.5" fill="#55aeb8" opacity=".55"/>`;
    }
  });

  s += `<path d="${tempPath(hours, radius)}" fill="none" stroke="url(#temp)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`;
  hours
    .filter((p) => ok(p.t))
    .forEach((p) => {
      const [x, y] = P(p.h, radius(+p.t));
      const key = +p.t === hi || +p.t === lo;
      s += `<circle cx="${x}" cy="${y}" r="${key ? 7 : 4}" fill="${+p.t === hi ? '#ff905a' : +p.t === lo ? '#63cdf2' : '#fff'}" stroke="#0a3038" stroke-width="2"/>`;
    });

  /* Center Medallion */
  s += `<circle cx="${CX}" cy="${CY}" r="148" fill="#fbf2dc"/><circle cx="${CX}" cy="${CY}" r="136" fill="none" stroke="#cdbb93" stroke-opacity=".6"/>`;
  s += `<g transform="translate(600 724)"><circle r="33" fill="#134650"/>${icon(detectedType, false)}</g>`;
  s += T(600, 834, deg(avgTemp), 72, '#0d3844', 800);
  s += T(600, 884, label, 34, '#1d6b63', 400, 'LZ');
  s += T(600, 920, `از ${deg(lo)} تا ${deg(hi)}`, 18, '#0d3844');

  /* Sunrise & Sunset Callout Cards */
  const sunCard = (h, x, end, name, color) => {
    const a = h * 15;
    const large = Math.abs(end - a) > 180 ? 1 : 0;
    return `<path d="M${P(h, 545)}L${P(h, 566)}A566 566 0 ${large} ${end > a ? 1 : 0} ${polar(end, 566)}L${x} 1268" fill="none" stroke="${color}" stroke-width="2.5"/>
      <circle cx="${P(h, 545)[0]}" cy="${P(h, 545)[1]}" r="7" fill="${color}" stroke="#fff" stroke-width="2"/>
      <rect x="${x - 85}" y="1268" width="170" height="94" rx="16" fill="#0a2b37" stroke="${color}" stroke-width="1.5"/>
      ${T(x, 1300, name, 17, color)}${T(x, 1345, fa(hm(h)), 38, '#fff', 800)}`;
  };
  s += sunCard(rise, 1090, 125, 'طلوع آفتاب', '#ffd488') + sunCard(set, 110, 235, 'غروب آفتاب', '#ff9d7e');

  /* Headline & Bottom Metric Cards */
  if (cfg.show_headline) {
    s += T(600, 1430, headline, 44, accent, 400, 'LZ');
  }
  const uv = top(get('uv'));
  const humAvg = avg(get('rh'));
  const windAvg = avg(get('wind'));
  const windMax = top(get('wind'));
  const ICONS = {
    rain: '<path d="M0-15C-6-6-11 0-11 6a11 11 0 0 0 22 0c0-6-5-12-11-21z"/>',
    hum: '<path d="M-6-13c-4 6-8 10-8 15a8 8 0 0 0 16 0c0-5-4-9-8-15zM9-5c-2 3-5 6-5 9a5 5 0 0 0 10 0c0-3-3-6-5-9z"/>',
    wind: '<path d="M-15-5H4a5 5 0 1 0-5-5M-15 2h26a5 5 0 1 1-5 5M-15 9h11"/>',
    uv: '<circle r="7"/><path d="M0-15v4M0 11v4M-15 0h4M11 0h4M-11-11l3 3M8 8l3 3M11-11L8-8M-8 8l-3 3"/>',
  };
  [
    ['rain', 'بارش', num(totalMm, 1), 'میلی‌متر', '#72dbe6'],
    ['hum', 'رطوبت', num(humAvg) + '٪', 'میانگین روز', '#8fd6b0'],
    ['wind', 'باد', windNum(windAvg), `${windMeta.fa} · اوج ${windNum(windMax)}`, '#c7dde8'],
    [
      'uv',
      'شاخص UV',
      num(uv, 1),
      !ok(uv) ? 'بدون داده' : uv < 3 ? 'کم' : uv < 6 ? 'متوسط' : uv < 8 ? 'زیاد' : 'بسیار زیاد',
      '#d7b7f2',
    ],
  ].forEach(([ic, name, value, sub, color], i) => {
    const x = 1029 - i * 286;
    s += `<rect x="${x - 135}" y="1456" width="270" height="116" rx="18" fill="#fff" fill-opacity=".065" stroke="${color}" stroke-opacity=".3"/>
      <circle cx="${x + 88}" cy="1514" r="30" fill="${color}" fill-opacity=".13"/>
      <g transform="translate(${x + 88} 1514)" fill="none" stroke="${color}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">${ICONS[ic]}</g>
      ${T(x - 32, 1485, name, 16, color)}${T(x - 32, 1533, value, 42, '#fff', 800)}${T(x - 32, 1561, sub, 13, '#b0d0cc', 300)}`;
  });

  if (cfg.show_footer_source) {
    s += T(
      600,
      1593,
      `داده: ${esc(data.source || 'Open-Meteo')} · کپسول: احتمال بارش · ≋ باد (${windMeta.short})`,
      12,
      '#9fc0bc',
      300
    );
  }

  return {
    innerSvg: s,
    metadata: {
      date: data.date,
      city: data.city,
      region: data.region,
      timezone: tz,
      calendar: day,
      weather: {
        temp_min: Math.round(convertTemp(lo, tempUnit)),
        temp_max: Math.round(convertTemp(hi, tempUnit)),
        temp_avg: Math.round(convertTemp(avgTemp, tempUnit)),
        temperature_unit: tempUnit === 'fahrenheit' ? '°F' : '°C',
        condition: label,
        condition_type: detectedType,
        theme_used: activeType,
        precipitation_mm: totalMm !== null ? Number(totalMm.toFixed(1)) : 0,
        humidity_avg: humAvg !== null ? Math.round(humAvg) : null,
        wind_avg: windAvg !== null ? Number(convertWind(windAvg, windUnit).toFixed(1)) : null,
        wind_max: windMax !== null ? Number(convertWind(windMax, windUnit).toFixed(1)) : null,
        wind_unit: windMeta.short,
        uv_max: uv !== null ? Number(uv.toFixed(1)) : null,
        sunrise: hm(rise),
        sunset: hm(set),
      },
    },
  };
}

/**
 * Wrap inner SVG into a resvg-ready RTL SVG document.
 * resvg ignores direction="rtl" for text-anchor and bidi order, so we swap
 * start/end anchors and wrap every <text> body (including nested <tspan>)
 * in RLE (\u202b) .. PDF (\u202c).
 */
export function prepareSvgForResvg(innerSvg, width = 3600) {
  const height = Math.round((width * 4) / 3);
  const fixed = innerSvg
    .replaceAll('text-anchor="start"', 'text-anchor="TMP_ANCHOR"')
    .replaceAll('text-anchor="end"', 'text-anchor="start"')
    .replaceAll('text-anchor="TMP_ANCHOR"', 'text-anchor="end"')
    .replace(/(<text [^>]*>)([\s\S]*?)<\/text>/g, (_m, open, content) => `${open}\u202b${content}\u202c</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 1600" width="${width}" height="${height}">${fixed}</svg>`;
}
