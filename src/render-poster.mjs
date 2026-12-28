#!/usr/bin/env node
/**
 * Headless CLI renderer for the Persian Weather Poster.
 *
 * Usage:
 *   node src/render-poster.mjs [--date YYYY-MM-DD] [--width 3600] [--quality low|medium|high|ultra]
 *                              [--out output/custom.png] [--save-svg] [--theme auto|rain|...]
 *                              [--config config.json] [--phrase 0]
 *
 * Backward-compatible positional args are also supported:
 *   node src/render-poster.mjs [YYYY-MM-DD] [output.png] [width]
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Resvg } from '@resvg/resvg-js';
import {
  buildPosterSvg,
  fetchWeatherData,
  formatLocalDate,
  mergeConfig,
  prepareSvgForResvg,
  resolveWidth,
  slugifyCity,
} from './poster-engine.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(here, '..');

function parseArgs(argv) {
  const opts = {
    date: null,
    out: null,
    width: null,
    quality: null,
    theme: null,
    saveSvg: null,
    config: path.join(rootDir, 'config.json'),
    phrase: 0,
  };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--date' && argv[i + 1]) opts.date = argv[++i];
    else if (a === '--out' && argv[i + 1]) opts.out = argv[++i];
    else if (a === '--width' && argv[i + 1]) opts.width = Number(argv[++i]);
    else if (a === '--quality' && argv[i + 1]) opts.quality = argv[++i];
    else if (a === '--theme' && argv[i + 1]) opts.theme = argv[++i];
    else if (a === '--config' && argv[i + 1]) opts.config = argv[++i];
    else if (a === '--phrase' && argv[i + 1]) opts.phrase = Number(argv[++i]) || 0;
    else if (a === '--save-svg') opts.saveSvg = true;
    else if (a === '--no-svg') opts.saveSvg = false;
    else if (!a.startsWith('-')) positional.push(a);
  }
  if (!opts.date && positional[0]) opts.date = positional[0];
  if (!opts.out && positional[1]) opts.out = positional[1];
  if (!opts.width && positional[2]) opts.width = Number(positional[2]);
  return opts;
}

function loadConfig(configPath) {
  if (fs.existsSync(configPath)) {
    return mergeConfig(JSON.parse(fs.readFileSync(configPath, 'utf8')));
  }
  const examplePath = path.join(rootDir, 'config.example.json');
  if (fs.existsSync(examplePath)) {
    return mergeConfig(JSON.parse(fs.readFileSync(examplePath, 'utf8')));
  }
  return mergeConfig({});
}

function discoverFonts() {
  const fontFiles = [];
  const searchDirs = [path.join(rootDir, 'assets', 'fonts')];
  if (process.env.HOME) {
    searchDirs.push(path.join(process.env.HOME, '.local/share/fonts'));
  }
  for (const f of ['Vazirmatn-Regular.ttf', 'Vazirmatn-Bold.ttf', 'Lalezar-Regular.ttf']) {
    for (const dir of searchDirs) {
      const p = path.join(dir, f);
      if (fs.existsSync(p)) {
        fontFiles.push(p);
        break;
      }
    }
  }
  return fontFiles;
}

async function main() {
  const startedAt = Date.now();
  const opts = parseArgs(process.argv.slice(2));
  const cfg = loadConfig(opts.config);

  const tz = cfg.city.timezone || 'Asia/Tehran';
  const date = opts.date || process.env.POSTER_DATE || formatLocalDate(tz);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
    throw new Error(`فرمت تاریخ نامعتبر است (باید YYYY-MM-DD باشد): ${date}`);
  }

  const width = resolveWidth(
    cfg.output,
    opts.width ?? (process.env.POSTER_WIDTH ? Number(process.env.POSTER_WIDTH) : null),
    opts.quality ?? process.env.POSTER_QUALITY ?? null
  );
  const height = Math.round((width * 4) / 3);
  const saveSvg = opts.saveSvg !== null ? opts.saveSvg : Boolean(cfg.output.save_svg);

  if (opts.theme) {
    cfg.poster.theme = opts.theme;
  }

  const slug = slugifyCity(cfg.city);
  const defaultFilename = (cfg.output.filename_template || 'weather-{slug}-{date}.png')
    .replaceAll('{slug}', slug)
    .replaceAll('{date}', date);
  const outPng = path.resolve(rootDir, opts.out || path.join('output', defaultFilename));
  fs.mkdirSync(path.dirname(outPng), { recursive: true });

  const weatherData = await fetchWeatherData(cfg.city, date, cfg.network);
  const { innerSvg, metadata } = buildPosterSvg(weatherData, cfg.poster, {
    phraseOffset: opts.phrase,
  });

  const svg = prepareSvgForResvg(innerSvg, width);
  let outSvg = null;
  if (saveSvg) {
    outSvg = outPng.replace(/\.png$/i, '.svg');
    fs.writeFileSync(outSvg, svg, 'utf8');
  }

  const fontFiles = discoverFonts();
  const resvg = new Resvg(svg, {
    fitTo: { mode: 'width', value: width },
    font: { fontFiles, loadSystemFonts: true, defaultFontFamily: 'Vazirmatn' },
  });
  const pngBuffer = resvg.render().asPng();
  fs.writeFileSync(outPng, pngBuffer);

  const result = {
    ok: true,
    date,
    png: outPng,
    filename: path.basename(outPng),
    svg: outSvg,
    width,
    height,
    bytes: pngBuffer.length,
    fonts: fontFiles.map((f) => path.basename(f)),
    render_ms: Date.now() - startedAt,
    ...metadata,
  };
  console.log(JSON.stringify(result));
}

main().catch((err) => {
  console.error(JSON.stringify({ ok: false, error: err?.message || String(err) }));
  process.exit(1);
});
