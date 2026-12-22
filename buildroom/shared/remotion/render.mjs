#!/usr/bin/env node
/*
 * Prototype: render the animated end card, lower third and captions in the member's brand with Remotion.
 * Not wired into any skill yet; see README.md.
 *
 * Usage
 *   node render.mjs sample/props.json [--ratios 9x16,4x5,1x1] [--out out/] [--only EndCard,LowerThird,Captions]
 *                   [--alpha prores|webm] [--stills] [--concurrency N]
 *
 * Writes, per ratio:
 *   <out>/<id>_endcard_<ratio>.mp4      H.264, no audio track (ffmpeg adds silence when it joins it)
 *   <out>/<id>_lowerthird_<ratio>.mov   ProRes 4444 with alpha (or .webm, VP9 with alpha, with --alpha webm)
 *   <out>/<id>_captions_<ratio>.mov     the same, word-by-word captions on a transparent background
 *   <out>/<id>_<piece>_<ratio>.png      with --stills: one frame of each (transparent where the video is)
 *   <out>/<id>.remotion.json            what was rendered, how long each took, the caption cues
 *
 * Props (paths relative to the props file):
 * {
 *  "id": "HL-demo", "fps": 30,
 *  "brand": {...},            the same brand object render_static.mjs takes: name, logo, display_font, body_font,
 *                             font_files, bg, fg, accent, muted
 *  "end_card": {"hook": "...", "sub": "", "url": "...", "cta": "...", "inset": {"src": "...", "caption": "..."}, "dur": 4},
 *                             (or the render_static spec's "copy" block: hook, sub, url, cta)
 *  "lower_third": {"name": "...", "title": "...", "dur": 5},
 *  "captions": {"transcript": "transcript.json", "size": 64, "max_chars": 26, "color": "", "box": "", "box_alpha": 0.6}
 * }
 *
 * Browser: REMOTION_BROWSER, else /opt/pw-browsers/chromium when it exists, else CHROME_PATH, else Remotion's own download
 * (chrome-headless-shell, about 90 MB, fetched once on first run).
 * License: set REMOTION_LICENSE_KEY if the business has a Remotion company license.
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { bundle } from '@remotion/bundler';
import { openBrowser, renderMedia, renderStill, selectComposition } from '@remotion/renderer';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PIECES = { EndCard: 'endcard', LowerThird: 'lowerthird', Captions: 'captions' };

function args(argv) {
  const a = { specs: [], ratios: ['9x16', '4x5', '1x1'], out: 'out', only: Object.keys(PIECES), alpha: 'prores', stills: false, concurrency: null };
  for (let i = 0; i < argv.length; i++) {
    const v = argv[i];
    if (v === '--ratios') a.ratios = argv[++i].split(',').map(s => s.trim()).filter(Boolean);
    else if (v === '--out') a.out = argv[++i];
    else if (v === '--only') a.only = argv[++i].split(',').map(s => s.trim());
    else if (v === '--alpha') a.alpha = argv[++i];
    else if (v === '--stills') a.stills = true;
    else if (v === '--concurrency') a.concurrency = Number(argv[++i]);
    else if (v.startsWith('--')) throw new Error('unknown option ' + v);
    else a.specs.push(v);
  }
  if (!a.specs.length) throw new Error('usage: node render.mjs props.json [--ratios 9x16,4x5,1x1] [--out out/] [--stills]');
  for (const p of a.only) if (!PIECES[p]) throw new Error(`--only: unknown composition ${p} (EndCard, LowerThird, Captions)`);
  if (!['prores', 'webm'].includes(a.alpha)) throw new Error('--alpha is prores or webm');
  return a;
}

// ---------- assets: everything is inlined so the browser never reads the disk or the network ----------

const MIME = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf' };
const dataUri = file => `data:${MIME[path.extname(file).toLowerCase()] || 'application/octet-stream'};base64,${fs.readFileSync(file).toString('base64')}`;
const resolveAsset = (base, p) => {
  if (!p) return p;
  if (/^(data:|https?:)/.test(p)) return p;
  const f = path.resolve(base, p);
  if (!fs.existsSync(f)) throw new Error('file not found: ' + f);
  return dataUri(f);
};

const CACHE = path.join(HERE, '.cache', 'fonts');

async function googleFontCss(family) {
  // Cached per family. The plain request (no browser user agent) returns one TTF per weight.
  const key = crypto.createHash('sha1').update(family).digest('hex').slice(0, 12);
  const cached = path.join(CACHE, key + '.css');
  if (fs.existsSync(cached)) return fs.readFileSync(cached, 'utf8');
  const fam = encodeURIComponent(family).replace(/%20/g, '+');
  let css = null;
  for (const q of [`family=${fam}:wght@400;600;700;800`, `family=${fam}:wght@400;700`, `family=${fam}`]) {
    const r = await fetch(`https://fonts.googleapis.com/css2?${q}&display=block`);
    if (r.ok) { css = await r.text(); break; }
  }
  if (!css) throw new Error('Google Fonts has no family named ' + family);
  const urls = [...new Set([...css.matchAll(/url\((https:[^)]+)\)/g)].map(m => m[1]))];
  for (const u of urls) {
    const r = await fetch(u);
    if (!r.ok) throw new Error('could not download ' + u);
    const ext = path.extname(new URL(u).pathname) || '.ttf';
    css = css.split(u).join(`data:${MIME[ext] || 'font/ttf'};base64,${Buffer.from(await r.arrayBuffer()).toString('base64')}`);
  }
  fs.mkdirSync(CACHE, { recursive: true });
  fs.writeFileSync(cached, css);
  return css;
}

async function fontCss(brand, base) {
  // font_files: {"display": "file.woff2" | [{"src": "file.ttf", "weight": 700}], "body": [...]}, as in render_static.mjs
  const local = brand.font_files || {};
  const faces = (fam, v) => (Array.isArray(v) ? v : v ? [{ src: v }] : [])
    .map(f => `@font-face{font-family:"${fam}";src:url("${resolveAsset(base, f.src)}");font-weight:${f.weight || '100 900'};font-style:${f.style || 'normal'};font-display:block}`).join('');
  let css = faces(brand.display_font, local.display) + faces(brand.body_font, local.body);
  const remote = [...new Set([[brand.display_font, local.display], [brand.body_font, local.body]].filter(([f, l]) => f && !l).map(([f]) => f))];
  for (const fam of remote) {
    try { css += await googleFontCss(fam); }
    catch (e) { console.warn(`WARN font "${fam}": ${e.message}. Falling back to a system font; add font_files to the brand to fix.`); }
  }
  return css;
}

// ---------- captions: transcribe.py's words → cues of at most two balanced lines ----------
// A simplified port of videolib.caption_lines: cues follow sentences, are at most max_chars a line and
// max_dur long, never end a line on "the", "a", "to"…, and each cue holds until the next begins.

const NO_END = new Set(['the', 'a', 'an', 'we', 'i', 'you', 'your', 'our', 'my', 'to', 'of', 'in', 'on', 'at', 'for', 'and', 'or',
  'but', 'with', 'by', 'is', 'are', 'be', "it's", 'it’s', 'this', 'that', 'every', 'one', 'no', 'its', 'their', 'his', 'her', 'who', 'which']);
const bare = w => w.toLowerCase().replace(/^[“”"'‘’(),.:;!?]+|[“”"'‘’(),.:;!?]+$/g, '');

function balance(words, maxChars) {
  const one = words.join(' ');
  if (one.length <= maxChars || words.length === 1) return [words.length];
  let best = null;
  for (let k = 1; k < words.length; k++) {
    const a = words.slice(0, k).join(' '), b = words.slice(k).join(' ');
    let worst = Math.max(a.length, b.length);
    if (NO_END.has(bare(words[k - 1]))) worst += 10;
    if (/[,;:]$/.test(words[k - 1])) worst -= 3;
    if (!best || worst < best[0]) best = [worst, [k, words.length - k], Math.max(a.length, b.length)];
  }
  return best[1];
}
const fits = (words, maxChars) => {
  const split = balance(words, maxChars);
  let i = 0;
  return split.every(n => { const ok = words.slice(i, i + n).join(' ').length <= maxChars; i += n; return ok; });
};

export function captionCues(words, maxChars = 26, maxDur = 3.4) {
  const sentences = [];
  let cur = [];
  words.forEach((w, i) => {
    cur.push(w);
    const nxt = words[i + 1];
    if (/[.?!]$/.test(w.w.trim()) || !nxt || nxt.start - w.end > .7) { sentences.push(cur); cur = []; }
  });
  const groups = [];
  for (const s of sentences) {
    let i = 0;
    while (i < s.length) {
      let j = i + 1;
      while (j < s.length && fits(s.slice(i, j + 1).map(w => w.w), maxChars) && s[j].end - s[i].start <= maxDur) j++;
      if (j < s.length) { // step back so no cue ends on a word that leans on the next, and no one-word tail
        let k = j;
        while (k > i + 2 && (NO_END.has(bare(s[k - 1].w)) || s.length - k < 2)) k--;
        j = k;
      }
      groups.push(s.slice(i, j));
      i = j;
    }
  }
  return groups.map((g, gi) => {
    const next = groups[gi + 1];
    const last = g[g.length - 1].end;
    const end = next && next[0].start - last < 1.5 ? next[0].start : last + .5;
    const split = balance(g.map(w => w.w), maxChars);
    const lines = [];
    let i = 0;
    for (const n of split) {
      lines.push(g.slice(i, i + n).map((w, k, arr) => ({ w: w.w, start: w.start, end: w.end, next: g[i + k + 1]?.start ?? end })));
      i += n;
    }
    return { start: g[0].start, end: +end.toFixed(3), lines };
  });
}

// ---------- props ----------

async function buildProps(specPath) {
  const base = path.dirname(path.resolve(specPath));
  const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
  const brand = { ...(spec.brand || {}) };
  if (!brand.name) throw new Error('brand.name is required');
  const css = await fontCss(brand, base);
  brand.logo = resolveAsset(base, brand.logo);
  delete brand.font_files;
  const copy = spec.copy || {};
  const end_card = { hook: copy.hook, sub: copy.sub, url: copy.url, cta: copy.cta, inset: spec.inset, ...(spec.end_card || {}) };
  if (end_card.inset?.src) end_card.inset = { ...end_card.inset, src: resolveAsset(base, end_card.inset.src) };
  let captions = { cues: [], end: 1 };
  if (spec.captions?.transcript) {
    const tr = JSON.parse(fs.readFileSync(path.resolve(base, spec.captions.transcript), 'utf8'));
    const words = (tr.words || []).filter(w => w.w && w.end > w.start);
    if (!words.length) throw new Error('the transcript has no timed words');
    const cues = captionCues(words, spec.captions.max_chars || 26, spec.captions.max_dur || 3.4);
    captions = { ...spec.captions, transcript: undefined, cues, end: +(cues[cues.length - 1].end + .1).toFixed(3), approximate: !!tr.approximate };
  }
  return {
    id: spec.id || path.basename(specPath, '.json'),
    props: { fps: spec.fps || 30, brand, fontCss: css, families: [brand.display_font, brand.body_font].filter(Boolean),
      end_card, lower_third: spec.lower_third || {}, captions },
  };
}

// ---------- render ----------

function browserExecutable() {
  // REMOTION_BROWSER wins; then the Playwright Chromium this repo's sandboxes carry; then CHROME_PATH
  // (the variable render_static.mjs reads); else Remotion downloads its own.
  for (const p of [process.env.REMOTION_BROWSER, '/opt/pw-browsers/chromium', process.env.CHROME_PATH]) if (p && fs.existsSync(p)) return p;
  return null; // Remotion downloads chrome-headless-shell once
}

const secs = t0 => +((performance.now() - t0) / 1000).toFixed(2);

async function main() {
  const a = args(process.argv.slice(2));
  const exe = browserExecutable();
  // A full Chrome or Chromium binary needs the new headless mode; Remotion's own download is the headless shell.
  const chromeMode = exe && !/headless[-_]shell/.test(exe) ? 'chrome-for-testing' : 'headless-shell';
  const t0 = performance.now();
  const serveUrl = await bundle({ entryPoint: path.join(HERE, 'src', 'index.jsx'), onProgress: () => {} });
  const bundleSecs = secs(t0);
  const browser = await openBrowser('chrome', { browserExecutable: exe, chromeMode, logLevel: 'error' });
  const common = { serveUrl, puppeteerInstance: browser, browserExecutable: exe, chromeMode, logLevel: 'error',
    licenseKey: process.env.REMOTION_LICENSE_KEY || null, ...(a.concurrency ? { concurrency: a.concurrency } : {}) };
  fs.mkdirSync(a.out, { recursive: true });
  let failed = 0;
  try {
    for (const specPath of a.specs) {
      const { id, props } = await buildProps(specPath);
      const report = { id, spec: specPath, browser: exe || 'remotion download', bundle_secs: bundleSecs, renders: [], cues: props.captions.cues.length, approximate_timing: props.captions.approximate || false };
      for (const ratio of a.ratios) {
        for (const comp of a.only) {
          if (comp === 'Captions' && !props.captions.cues.length) continue;
          if (comp === 'LowerThird' && !props.lower_third.name) continue;
          const inputProps = { ...props, ratio };
          const alpha = comp !== 'EndCard';
          const ext = !alpha ? 'mp4' : a.alpha === 'webm' ? 'webm' : 'mov';
          const out = path.join(a.out, `${id}_${PIECES[comp]}_${ratio}.${ext}`);
          const t1 = performance.now();
          try {
            const composition = await selectComposition({ ...common, id: comp, inputProps });
            await renderMedia({
              ...common, composition, inputProps, outputLocation: out, overwrite: true,
              ...(alpha
                ? (a.alpha === 'webm'
                  ? { codec: 'vp9', imageFormat: 'png', pixelFormat: 'yuva420p' }
                  : { codec: 'prores', proResProfile: '4444', imageFormat: 'png', pixelFormat: 'yuva444p10le' })
                : { codec: 'h264', imageFormat: 'jpeg', jpegQuality: 92, crf: 18, pixelFormat: 'yuv420p' }),
            });
            const entry = { composition: comp, ratio, out, seconds: +(composition.durationInFrames / composition.fps).toFixed(2), frames: composition.durationInFrames, render_secs: secs(t1) };
            if (a.stills) {
              // EndCard: its last (held) frame. LowerThird: mid-hold. Captions: inside the second cue, mid-word.
              const cue = props.captions.cues[1] || props.captions.cues[0];
              const w = cue?.lines[0][Math.min(1, cue.lines[0].length - 1)];
              const frame = comp === 'EndCard' ? composition.durationInFrames - 1
                : comp === 'LowerThird' ? Math.round(composition.durationInFrames / 2)
                : Math.round(((w.start + w.end) / 2) * composition.fps);
              const png = path.join(a.out, `${id}_${PIECES[comp]}_${ratio}.png`);
              await renderStill({ ...common, composition, inputProps, frame, output: png, imageFormat: 'png', overwrite: true });
              entry.still = png;
            }
            report.renders.push(entry);
            console.log(`rendered ${out}  (${entry.seconds}s of video in ${entry.render_secs}s)`);
          } catch (e) {
            failed++;
            report.renders.push({ composition: comp, ratio, error: e.message.split('\n')[0] });
            console.error(`FAILED ${comp} ${ratio}: ${e.message.split('\n')[0]}`);
          }
        }
      }
      fs.writeFileSync(path.join(a.out, `${id}.remotion.json`), JSON.stringify({ ...report, caption_cues: props.captions.cues.map(c => ({ start: c.start, end: c.end, lines: c.lines.map(l => l.map(w => w.w).join(' ')) })) }, null, 1));
    }
  } finally {
    await browser.close({ silent: true }).catch(() => {});
  }
  console.log(`bundle ${bundleSecs}s, total ${secs(t0)}s`);
  process.exit(failed ? 1 : 0);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(e => { console.error('ERROR ' + e.message); process.exit(2); });
}
