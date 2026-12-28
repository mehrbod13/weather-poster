import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import {
  buildPosterSvg,
  esc,
  getTimezoneOffsetMinutes,
  prepareSvgForResvg,
  resolveWidth,
  slugifyCity,
  sunTimes,
} from '../src/poster-engine.mjs';

function sampleWeather(overrides = {}) {
  const hours = Array.from({ length: 24 }, (_, h) => ({
    h,
    t: 10 + Math.sin(((h - 6) / 24) * Math.PI * 2) * 6,
    rh: 60,
    pop: h === 14 ? 70 : 10,
    mm: h === 14 ? 1.5 : 0,
    code: h === 14 ? 61 : 2,
    wind: 12,
    uv: h >= 10 && h <= 15 ? 5 : 0,
  }));
  return {
    city: 'شیراز',
    region: 'فارس',
    lat: 29.5918,
    lon: 52.5837,
    timezone: 'Asia/Tehran',
    date: '2026-12-28',
    hours,
    sunrise: 6.85,
    sunset: 17.15,
    source: 'Open-Meteo.com · خروجی مدل عددی',
    ...overrides,
  };
}

test('resolveWidth respects presets, custom width, and clamps bounds', () => {
  assert.equal(resolveWidth({ quality: 'low', width: 3600 }), 1200);
  assert.equal(resolveWidth({ quality: 'medium', width: 3600 }), 2400);
  assert.equal(resolveWidth({ quality: 'high', width: 1200 }), 3600);
  assert.equal(resolveWidth({ quality: 'ultra', width: 1200 }), 4800);
  assert.equal(resolveWidth({ quality: 'custom', width: 2000 }), 2000);
  assert.equal(resolveWidth({ quality: 'custom', width: 99999 }), 6000);
  assert.equal(resolveWidth({ quality: 'custom', width: 100 }), 600);
  assert.equal(resolveWidth({ quality: 'high' }, 1800), 1800);
});

test('slugifyCity produces clean ASCII slugs', () => {
  assert.equal(slugifyCity({ name_en: 'Bandar Abbas' }), 'bandar-abbas');
  assert.equal(slugifyCity({ slug: 'esfahan', name_en: 'Isfahan' }), 'esfahan');
  assert.equal(slugifyCity({ name_fa: 'رشت' }), 'city');
});

test('sunTimes computes valid local times for non-Iran timezones', () => {
  const offsetTokyo = getTimezoneOffsetMinutes('Asia/Tokyo', '2026-06-21');
  assert.equal(offsetTokyo, 540);
  const tokyo = sunTimes('2026-06-21', 35.6762, 139.6503, 'Asia/Tokyo');
  assert.ok(tokyo.rise > 4 && tokyo.rise < 6, `unexpected Tokyo sunrise: ${tokyo.rise}`);
  assert.ok(tokyo.set > 18 && tokyo.set < 20, `unexpected Tokyo sunset: ${tokyo.set}`);
});

test('esc escapes HTML/XML special characters including single quotes', () => {
  assert.equal(esc(`<tag a="1" b='2'>&`), '&lt;tag a=&quot;1&quot; b=&#39;2&#39;&gt;&amp;');
});

test('buildPosterSvg renders non-default city cleanly with custom units, escaping, and negative phraseOffset', () => {
  const data = sampleWeather({
    city: 'شیراز <x>',
    region: "فارس 'A&B'",
  });
  const { innerSvg, metadata } = buildPosterSvg(
    data,
    {
      theme: 'rain',
      temperature_unit: 'fahrenheit',
      wind_unit: 'ms',
      calendar: 'jalali',
      show_headline: true,
      custom_headline: '<script>alert(1)</script>',
      show_footer_source: true,
    },
    { phraseOffset: -3, fontCSS: '</style><script>bad()</script>' }
  );

  assert.ok(innerSvg.includes('شیراز &lt;x&gt;'));
  assert.ok(innerSvg.includes('&#39;A&amp;B&#39;'));
  assert.ok(!innerSvg.includes('<script>'));
  assert.ok(innerSvg.includes('متر بر ثانیه'));
  assert.equal(metadata.weather.temperature_unit, '°F');
  assert.equal(metadata.weather.wind_unit, 'm/s');
  assert.equal(metadata.weather.theme_used, 'rain');

  const resvgSvg = prepareSvgForResvg(innerSvg, 2400);
  assert.ok(resvgSvg.includes('width="2400" height="3200"'));
  assert.ok(resvgSvg.includes('\u202b'));
  assert.ok(resvgSvg.includes('\u202c'));
});

test('render-poster.mjs rejects path traversal, non-png output, unknown flags, and invalid dates', () => {
  const cases = [
    ['--out', '../escape.png'],
    ['--out', 'output/noext'],
    ['--bogus', 'value'],
    ['--date', '2026-02-31'],
    ['--phrase', '-1'],
  ];
  for (const args of cases) {
    const res = spawnSync(process.execPath, ['src/render-poster.mjs', ...args], {
      encoding: 'utf8',
    });
    assert.notEqual(res.status, 0, `expected failure for args: ${args.join(' ')}`);
  }
});
