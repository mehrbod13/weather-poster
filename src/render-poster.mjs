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

function isValidCalendarDate(dateStr) {
  if (typeof dateStr !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return false;
  const [y, m, d] = dateStr.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
}

function assertSafeOutputPath(outPng, root) {
  const outputDir = path.resolve(root, 'output');
  const resolvedOut = path.resolve(outPng);
  if (!resolvedOut.startsWith(outputDir + path.sep)) {
    throw new Error(`Output path must be inside output/: ${outPng}`);
  }
  if (!/\.png$/i.test(resolvedOut)) {
    throw new Error('Output filename must end with .png');
  }
  // Check symlinks on target or existing ancestors inside outputDir
  if (fs.existsSync(outputDir)) {
    const realOutputDir = fs.realpathSync(outputDir);
    let cursor = resolvedOut;
    while (!fs.existsSync(cursor) && cursor !== outputDir) {
      cursor = path.dirname(cursor);
    }
    if (fs.existsSync(cursor)) {
      const stat = fs.lstatSync(cursor);
      if (stat.isSymbolicLink()) {
        throw new Error('Refusing to write through symlink');
      }
      const realCursor = fs.realpathSync(cursor);
      if (realCursor !== realOutputDir && !realCursor.startsWith(realOutputDir + path.sep)) {
        throw new Error('Output path escapes output/ directory');
      }
    }
  }
  return resolvedOut;
}

function parseArgs(argv) {
  const opts = {
    date: null,
    out: null,
    width: null,
    quality: null,
    theme: null,
    saveSvg: null,
    config: path.join(rootDir, 'config.json'),
    configExplicit: false,
    phrase: 0,
  };
  const requireValue = (flag, idx) => {
    const val = argv[idx + 1];
    if (val === undefined || val === '' || val.startsWith('-')) {
      throw new Error(`Option ${flag} requires a value`);
    }
    return val;
  };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--date') { opts.date = requireValue(a, i++); }
    else if (a === '--out') { opts.out = requireValue(a, i++); }
    else if (a === '--width') { opts.width = Number(requireValue(a, i++)); }
    else if (a === '--quality') { opts.quality = requireValue(a, i++); }
    else if (a === '--theme') { opts.theme = requireValue(a, i++); }
    else if (a === '--config') { opts.config = requireValue(a, i++); opts.configExplicit = true; }
    else if (a === '--phrase') {
      const raw = Number(requireValue(a, i++));
      if (!Number.isInteger(raw) || raw < 0) throw new Error('--phrase must be a non-negative integer');
      opts.phrase = raw;
    }
    else if (a === '--save-svg') opts.saveSvg = true;
    else if (a === '--no-svg') opts.saveSvg = false;
    else if (a.startsWith('-')) throw new Error(`Unknown option: ${a}`);
    else positional.push(a);
  }
  if (!opts.date && positional[0]) opts.date = positional[0];
  if (!opts.out && positional[1]) opts.out = positional[1];
  if (!opts.width && positional[2]) opts.width = Number(positional[2]);
  return opts;
}

function loadConfig(configPath, explicit = false) {
  if (fs.existsSync(configPath)) {
    return mergeConfig(JSON.parse(fs.readFileSync(configPath, 'utf8')));
  }
  if (explicit) {
    throw new Error(`Config file not found: ${path.basename(configPath)}`);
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
  const cfg = loadConfig(opts.config, opts.configExplicit);

  const tz = cfg.city.timezone || 'Asia/Tehran';
  const date = opts.date || process.env.POSTER_DATE || formatLocalDate(tz);
  if (!isValidCalendarDate(date)) {
    throw new Error(`Invalid calendar date (expected YYYY-MM-DD): ${date}`);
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
  const rawTemplate = String(cfg.output.filename_template || 'weather-{slug}-{date}.png').trim();
  const defaultFilename = rawTemplate
    .replaceAll('{slug}', slug)
    .replaceAll('{date}', date);
  if (
    !defaultFilename ||
    defaultFilename.startsWith('.') ||
    defaultFilename.includes('/') ||
    defaultFilename.includes('\\') ||
    defaultFilename.includes('..') ||
    !/\.png$/i.test(defaultFilename)
  ) {
    throw new Error('Invalid output filename (must be a simple .png filename)');
  }
  const candidateOut = opts.out
    ? path.resolve(rootDir, opts.out)
    : path.resolve(rootDir, 'output', defaultFilename);
  const outPng = assertSafeOutputPath(candidateOut, rootDir);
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
