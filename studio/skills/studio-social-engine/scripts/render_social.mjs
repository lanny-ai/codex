#!/usr/bin/env node
/*
 * Social Engine renderer: Instagram carousel slides and single cards, story frames, and Facebook Page post images,
 * set in the builder's brand fonts and colors with every word taken from the approved spec. Adapted from the LinkedIn
 * Engine's render_linkedin.mjs (which is not changed): the same brand kit reading, fit, contrast and fonts-loaded checks.
 *
 * Usage
 *   node render_social.mjs social/specs/2026-12-08-ig.json [more specs...] --out social/renders/
 *
 * Needs Playwright (npm i playwright, then npx playwright install chromium), or CHROME_PATH pointing at an installed
 * Chrome, Edge or Chromium. Only local files are loaded: any other request is blocked and FAILs the image.
 *
 * Layouts and exact sizes (width x height, in pixels)
 *   ig-carousel  "ratio": "3:4" 1080x1440 (default) or "4:5" 1080x1350, one PNG per slide: <id>_01.png, <id>_02.png ...
 *   ig-card      "ratio": "3:4" 1080x1440 (default) or "4:5" 1080x1350: <id>.png
 *   story        1080x1920, one PNG per frame: <id>_01.png ... (story frames, also Reel covers)
 *   fb-post      "ratio": "4:5" 1080x1350 (default) or "1:1" 1080x1080: <id>.png
 *   "format": "jpg" in any spec writes JPEG files (.jpg) instead of PNG. GoHighLevel's Social Planner takes Instagram
 *   story frames as JPEG only, so story frames that go through it are rendered with "format": "jpg". JPEG files are
 *   also smaller.
 *
 * Checks (in <id>.report.json; exit code 1 when any image FAILs)
 *   exact pixel size of every image; text fits; type size (headlines at least 56 px, every other line at least 40 px);
 *   contrast (text 4.5:1; the accent and muted colors 3:1 when they carry text); every declared brand font loaded;
 *   safe area: every line of text inside the center 3:4 crop the profile grid shows, with a 6% margin
 *   (1080x1350: x from 34 to 1046 is the crop). A 1:1 Facebook image keeps the 6% margin only (Facebook has no
 *   3:4 grid crop). Stories keep text out of the top 250 px and bottom 250 px (a community convention, not a Meta
 *   rule) and 6% at the sides; the logo, the mark and the quote mark stay inside the safe area too; slide 2 has its
 *   own headline (it may be the first slide people see); every image has a headline or content; no word is wider
 *   than its line; a byline takes at most 2 lines.
 *   Notes (not FAILs): an image with no alt text, a carousel outside 6 to 10 slides, a headline over about 12 words
 *   (a quote is the client's words, carried character for character, so it is never counted; emoji are not words).
 * The report also carries every image's file name and alt text, so the image and its upload text travel together.
 * Files: each image and the report are written under a hidden temporary name (.render-<process>-...part) and get their
 * final name only when the whole spec is done, so a run that is stopped halfway never leaves a finished-looking image;
 * leftovers are removed by the next run. The images of a spec that FAILs are named <name>.FAILED.png. Before a spec's
 * files are written, or when a spec is REFUSED, that id's older images and report in the output folder are removed.
 *
 * Refused (nothing rendered for that spec, the others still render; exit code 2): a spec or kit that is not valid JSON
 * or has a field of the wrong type, an id that is not a plain file name (letters, digits, hyphen, underscore; not starting
 * with a hyphen), a second spec in the same run with the same id, an unknown slide kind, a color that is not #rgb,
 * #rrggbb, #rrggbbaa (the transparency is dropped, with a note), rgb(r, g, b) or a CSS color name, a font name with
 * anything but letters, digits, spaces and hyphens, a weight that is not a number, and a kit with no colors.
 *
 * Spec (paths relative to the spec file)
 * {
 *  "id": "2026-12-08-ig", "layout": "ig-carousel|ig-card|story|fb-post", "ratio": "3:4",
 *  "brand": "../../Design/System/tokens.json",  (the builder's locked brand kit: logo, colors and typefaces come from it.
 *                                             {"kit": "<path>", ...} takes the kit and overrides a field.)
 *  "ground": "reverse",                      (optional, with a kit: the kit's reverse colors)
 *  "brand": {"name": "...", "display_font": "...", "body_font": "...", "font_files": {"display": [{"src": "...", "weight": 700}], "body": [...]},
 *            "bg": "#...", "fg": "#...", "accent": "#...", "muted": "#...", "logo": "...", "mark": "..."},
 *                                            (no kit yet: spell the brand out; with no brand at all a plain dark default is used)
 *  "alt": "...",                             (card and Facebook post: the alt text)
 *  "copy": {"kicker": "...", "headline": "...", "sub": "...", "author": "...", "swipe": "Swipe"},
 *  "slides": [{"kind": "hook", "title": "...", "sub": "...", "alt": "..."},
 *             {"kind": "point", "title": "...", "body": "...", "alt": "..."},   (numbered from 1 over point slides; "n" sets it, "" hides it)
 *             {"kind": "list", "title": "...", "items": ["...", "..."], "alt": "..."},
 *             {"kind": "quote", "quote": "...", "who": "...", "alt": "..."},
 *             {"kind": "cta", "title": "...", "sub": "...", "alt": "..."}],
 *  "frames": [{"kicker": "...", "title": "...", "body": "...", "alt": "..."}],   (story)
 *  "inset": [top, right, bottom, left]       (optional, px from the image edges: where the text box sits, for example
 *                                             to leave room for a sticker; the safe area check still applies)
 * }
 * The look is flat and typographic on purpose: the logo, one headline, a hairline and a byline, in the brand's own colors.
 * No glows, gradients, pills or shapes are drawn: they are what makes an image look machine-made. A headline may mark
 * the words that carry it with asterisks: "Your résumé is *not* the problem." Those words take the accent color, flat.
 */
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';

const SIZES = {
  'ig-carousel': { '3:4': [1080, 1440], '4:5': [1080, 1350] },
  'ig-card': { '3:4': [1080, 1440], '4:5': [1080, 1350] },
  story: { '9:16': [1080, 1920] },
  'fb-post': { '4:5': [1080, 1350], '1:1': [1080, 1080] },
};
const MIN_PX = 40, HEAD_MIN_PX = 56, STORY_BAND = 250, MARGIN = 0.06, HEAD_WORDS = 12;
const KINDS = ['hook', 'point', 'list', 'quote', 'cta'];

// Every value that reaches the page's CSS is checked here first, so input is only ever data, never markup or style.
// The CSS color names (CSS takes either spelling of gray; the e spelling is read as the a spelling).
const NAMED = Object.fromEntries((
  'aliceblue:f0f8ff antiquewhite:faebd7 aqua:00ffff aquamarine:7fffd4 azure:f0ffff beige:f5f5dc bisque:ffe4c4 ' +
  'black:000000 blanchedalmond:ffebcd blue:0000ff blueviolet:8a2be2 brown:a52a2a burlywood:deb887 cadetblue:5f9ea0 ' +
  'chartreuse:7fff00 chocolate:d2691e coral:ff7f50 cornflowerblue:6495ed cornsilk:fff8dc crimson:dc143c cyan:00ffff ' +
  'darkblue:00008b darkcyan:008b8b darkgoldenrod:b8860b darkgray:a9a9a9 darkgreen:006400 darkkhaki:bdb76b ' +
  'darkmagenta:8b008b darkolivegreen:556b2f darkorange:ff8c00 darkorchid:9932cc darkred:8b0000 darksalmon:e9967a ' +
  'darkseagreen:8fbc8f darkslateblue:483d8b darkslategray:2f4f4f darkturquoise:00ced1 darkviolet:9400d3 ' +
  'deeppink:ff1493 deepskyblue:00bfff dimgray:696969 dodgerblue:1e90ff firebrick:b22222 floralwhite:fffaf0 ' +
  'forestgreen:228b22 fuchsia:ff00ff gainsboro:dcdcdc ghostwhite:f8f8ff gold:ffd700 goldenrod:daa520 gray:808080 ' +
  'green:008000 greenyellow:adff2f honeydew:f0fff0 hotpink:ff69b4 indianred:cd5c5c indigo:4b0082 ivory:fffff0 ' +
  'khaki:f0e68c lavender:e6e6fa lavenderblush:fff0f5 lawngreen:7cfc00 lemonchiffon:fffacd lightblue:add8e6 ' +
  'lightcoral:f08080 lightcyan:e0ffff lightgoldenrodyellow:fafad2 lightgray:d3d3d3 lightgreen:90ee90 ' +
  'lightpink:ffb6c1 lightsalmon:ffa07a lightseagreen:20b2aa lightskyblue:87cefa lightslategray:778899 ' +
  'lightsteelblue:b0c4de lightyellow:ffffe0 lime:00ff00 limegreen:32cd32 linen:faf0e6 magenta:ff00ff maroon:800000 ' +
  'mediumaquamarine:66cdaa mediumblue:0000cd mediumorchid:ba55d3 mediumpurple:9370db mediumseagreen:3cb371 ' +
  'mediumslateblue:7b68ee mediumspringgreen:00fa9a mediumturquoise:48d1cc mediumvioletred:c71585 midnightblue:191970 ' +
  'mintcream:f5fffa mistyrose:ffe4e1 moccasin:ffe4b5 navajowhite:ffdead navy:000080 oldlace:fdf5e6 olive:808000 ' +
  'olivedrab:6b8e23 orange:ffa500 orangered:ff4500 orchid:da70d6 palegoldenrod:eee8aa palegreen:98fb98 ' +
  'paleturquoise:afeeee palevioletred:db7093 papayawhip:ffefd5 peachpuff:ffdab9 peru:cd853f pink:ffc0cb plum:dda0dd ' +
  'powderblue:b0e0e6 purple:800080 rebeccapurple:663399 red:ff0000 rosybrown:bc8f8f royalblue:4169e1 ' +
  'saddlebrown:8b4513 salmon:fa8072 sandybrown:f4a460 seagreen:2e8b57 seashell:fff5ee sienna:a0522d silver:c0c0c0 ' +
  'skyblue:87ceeb slateblue:6a5acd slategray:708090 snow:fffafa springgreen:00ff7f steelblue:4682b4 tan:d2b48c ' +
  'teal:008080 thistle:d8bfd8 tomato:ff6347 turquoise:40e0d0 violet:ee82ee wheat:f5deb3 white:ffffff ' +
  'whitesmoke:f5f5f5 yellow:ffff00 yellowgreen:9acd32').split(' ').map(p => p.split(':')).map(([k, v]) => [k, '#' + v]));
function toHex(v) {
  const s = String(v).trim().toLowerCase();
  let m = /^#([0-9a-f]{3}|[0-9a-f]{6})([0-9a-f]{2})?$/.exec(s);
  if (m && (m[1].length === 6 || !m[2])) return '#' + (m[1].length === 3 ? [...m[1]].map(c => c + c).join('') : m[1]);
  m = /^rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)$/.exec(s);
  if (m && m.slice(1).every(n => +n <= 255)) return '#' + m.slice(1).map(n => (+n).toString(16).padStart(2, '0')).join('');
  return NAMED[s.replace(/(gr)e(y)/, '$1a$2')] || null;
}
const shown = v => { const s = JSON.stringify(v) ?? String(v); return s.length > 50 ? s.slice(0, 50) + '...' : s; };
const isWeb = p => /^([a-z][a-z0-9+.-]*:)?\/\//i.test(String(p || ''));
function checkWeight(v, where) {
  if (v == null || v === '') return undefined;
  const n = Number(v);
  if (!/^\s*\d+\s*$/.test(String(v)) || n < 1 || n > 1000) throw new Error(`${where} ${shown(v)} is not a font weight (a number such as 400 or 700)`);
  return n;
}
// Checks the brand's colors, font names and weights, and turns every color into #rrggbb. Anything else is refused.
function checkBrand(b, where, notes) {
  for (const k of ['bg', 'fg', 'accent', 'muted', 'line']) {
    if (b[k] == null || b[k] === '') { delete b[k]; continue; }
    const hex = typeof b[k] === 'string' ? toHex(b[k]) : null;
    if (!hex) throw new Error(`${where} color "${k}" ${shown(b[k])} is not a color: use #rgb, #rrggbb, rgb(r, g, b) or a color name such as white or navy`);
    if (/^#[0-9a-f]{8}$/i.test(b[k].trim())) notes.push(`color "${k}" ${b[k].trim()}: the last two digits (transparency) were dropped, so ${hex} is used`);
    b[k] = hex;
  }
  for (const k of ['display_font', 'body_font']) {
    if (b[k] == null || b[k] === '') { delete b[k]; continue; }
    if (typeof b[k] !== 'string' || !/^[\p{L}\p{N} -]{1,64}$/u.test(b[k]))
      throw new Error(`${where} "${k}" ${shown(b[k])} is not a font name (letters, digits, spaces and hyphens only)`);
  }
  b.head_weight = checkWeight(b.head_weight, `${where} heading font weight`);
  for (const [role, v] of Object.entries(b.font_files || {})) {
    if (v == null) continue;
    for (const f of Array.isArray(v) ? v : [v]) {
      const src = f && typeof f === 'object' ? f.src : f;
      if (typeof src !== 'string' || !src) throw new Error(`${where} font_files.${role}: each font file needs a "src" path`);
      if (f && typeof f === 'object') f.weight = checkWeight(f.weight, `${where} font_files.${role} weight`);
    }
  }
  for (const k of ['name', 'logo', 'mark']) if (b[k] != null && typeof b[k] !== 'string') throw new Error(`${where} "${k}" must be text`);
  return b;
}

// Plain messages for a spec of the wrong shape, before anything is drawn.
const TEXT = v => v == null || typeof v === 'string' || typeof v === 'number';
// The id names the image files: a plain file name only, so nothing is written outside the output folder, and never one
// that starts with a hyphen (it would read as a command option). With no id, the spec's file name is made safe.
const ID = /^[A-Za-z0-9_][A-Za-z0-9_-]{0,99}$/;
function idOf(spec, specPath) {
  if (spec.id != null) return TEXT(spec.id) && ID.test(String(spec.id)) ? String(spec.id) : null;
  return path.basename(specPath).replace(/\.json$/i, '').replace(/[^A-Za-z0-9_-]+/g, '-').replace(/^-+/, '').slice(0, 100) || 'image';
}
function checkSpec(spec) {
  if (!spec || typeof spec !== 'object' || Array.isArray(spec)) throw new Error('the spec must be a JSON object ({...})');
  const need = (ok, what) => { if (!ok) throw new Error(what); };
  const texts = (o, keys, where) => { for (const k of keys) need(TEXT(o[k]), `"${where}${k}" must be text, not ${shown(o[k])}`); };
  need(spec.id == null || (TEXT(spec.id) && ID.test(String(spec.id))),
    `"id" ${shown(spec.id)} must be a plain file name: letters, digits, hyphens and underscores only, not starting with a hyphen`);
  need(typeof spec.layout === 'string', `"layout" must be one of ${Object.keys(SIZES).join(', ')}`);
  need(spec.ratio == null || typeof spec.ratio === 'string', `"ratio" must be text such as "3:4", not ${shown(spec.ratio)}`);
  need(spec.format == null || spec.format === 'png' || spec.format === 'jpg', `"format" must be "png" or "jpg", not ${shown(spec.format)}`);
  need(spec.brand == null || typeof spec.brand === 'string' || (typeof spec.brand === 'object' && !Array.isArray(spec.brand)),
    '"brand" must be the path of the brand kit or an object ({"name": ..., "bg": ...})');
  need(spec.copy == null || (typeof spec.copy === 'object' && !Array.isArray(spec.copy)), '"copy" must be an object ({"headline": ...})');
  texts(spec.copy || {}, ['kicker', 'headline', 'sub', 'author', 'swipe'], 'copy.');
  texts(spec, ['alt', 'title'], '');
  need(spec.ground == null || spec.ground === 'reverse', '"ground" can only be "reverse"');
  need(spec.inset == null || (Array.isArray(spec.inset) && spec.inset.length === 4 && spec.inset.every(v => typeof v === 'number' && v >= 0 && v < 1000)),
    '"inset" must be four numbers of pixels: [top, right, bottom, left]');
  for (const key of ['slides', 'frames']) {
    if (spec[key] == null) continue;
    need(Array.isArray(spec[key]), `"${key}" must be a list ([...]), not ${shown(spec[key])}`);
    spec[key].forEach((s, i) => {
      const where = `${key}[${i + 1}]`;
      need(s && typeof s === 'object' && !Array.isArray(s), `${where} must be an object ({...}), not ${shown(s)}`);
      texts(s, ['title', 'sub', 'body', 'quote', 'who', 'alt', 'kicker', 'swipe'], where + '.');
      if (key === 'slides') {
        need(s.kind == null || KINDS.includes(s.kind), `${where}.kind ${shown(s.kind)} is not a slide kind: use ${KINDS.join(', ')}`);
        need(s.items == null || (Array.isArray(s.items) && s.items.every(x => TEXT(x))), `${where}.items must be a list of lines (["...", "..."])`);
        need(s.n == null || s.n === false || TEXT(s.n), `${where}.n must be a number or ""`);
      }
    });
  }
}

function readJson(file, what) {
  let raw;
  try { raw = fs.readFileSync(file, 'utf8'); } catch (e) { throw new Error(`${what} ${file} could not be read (${e.code || e.message})`); }
  if (!raw.trim()) throw new Error(`${what} ${file} is empty`);
  try { return JSON.parse(raw.replace(/^﻿/, '')); } catch (e) { throw new Error(`${what} ${file} is not valid JSON (${e.message})`); }
}

const NO_IMAGES = 'NEXT: If pictures cannot be made on this computer, build the page without them: social_today.py build ' +
  'social/posts/<id>.json social/Today-<id>.html --no-images. The builder makes each picture in Canva or the phone from the words on the page.';

function loadPlaywright() {
  for (const from of [path.join(process.cwd(), 'noop.js'), fileURLToPath(import.meta.url)]) {
    const req = createRequire(from);
    for (const name of ['playwright', 'playwright-core']) {
      try { return req(name); } catch { /* next */ }
    }
  }
  console.error('Playwright not found. Run: npm i playwright && npx playwright install chromium\n(or npm i playwright-core and set CHROME_PATH to an installed Chrome).\n' + NO_IMAGES);
  process.exit(2);
}

// Chromium puts a Unix socket under TMPDIR; a long TMPDIR passes the 108-byte socket path limit. Use /tmp then.
function shortTmp() {
  const t = process.env.TMPDIR || process.env.TMP || process.env.TEMP;
  if (process.platform === 'win32' || !t || t.length <= 60) return;
  for (const d of ['/tmp', '/var/tmp']) {
    try { fs.accessSync(d, fs.constants.W_OK); process.env.TMPDIR = d; return; } catch { /* next */ }
  }
}

async function launch(pw) {
  shortTmp();
  const candidates = [process.env.CHROME_PATH, undefined, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/opt/pw-browsers/chromium'];
  let last;
  for (const exe of candidates) {
    if (exe && !fs.existsSync(exe)) continue;
    try { return await pw.chromium.launch(exe ? { executablePath: exe } : {}); } catch (e) { last = e; }
  }
  console.error('Could not start Chromium. Run npx playwright install chromium, or set CHROME_PATH.\n' + NO_IMAGES + '\n' + (last?.message || ''));
  process.exit(2);
}

const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const rich = s => esc(s).replace(/\*([^*]+)\*/g, '<span class="hl">$1</span>');
const fileUrl = (base, p) => p ? pathToFileURL(path.resolve(base, p)).href : '';
const words = t => String(t || '').split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
function lum(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || ''); if (!m) return null;
  const n = parseInt(m[1], 16), ch = [n >> 16 & 255, n >> 8 & 255, n & 255].map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
  return .2126 * ch[0] + .7152 * ch[1] + .0722 * ch[2];
}
const contrast = (a, b) => { const x = lum(a), y = lum(b); if (x == null || y == null) return null; return +(((Math.max(x, y) + .05) / (Math.min(x, y) + .05)).toFixed(2)); };
const onColor = bg => (contrast('#111111', bg) ?? 0) >= (contrast('#ffffff', bg) ?? 0) ? '#111111' : '#ffffff';
const crop = t => Array.isArray(t) && t.length === 4 ? `object-view-box:inset(${t.map(v => (+v || 0) + '%').join(' ')});` : '';

// The brand comes from the builder's locked kit (Design/System/tokens.json, written by the Brand Kit session) whenever the
// spec names one, read exactly as the LinkedIn renderer reads it. A spec with no kit spells its brand out.
function resolveBrand(spec, base, notes) {
  const b = spec.brand;
  const kit = typeof b === 'string' ? b : (b && typeof b === 'object' ? b.kit : null);
  if (!kit) {
    if (spec.ground === 'reverse') notes.push('"ground": "reverse" was ignored: it takes the reverse colors from a brand kit, and this spec names none');
    return checkBrand({ ...((b && typeof b === 'object') ? b : {}), source: b && typeof b === 'object' && Object.keys(b).length ? 'spec' : 'default' }, 'the spec\'s brand', notes);
  }
  if (typeof kit !== 'string') throw new Error('"brand.kit" must be the path of the brand kit');
  const file = path.resolve(base, kit);
  if (!fs.existsSync(file)) throw new Error(`brand kit not found: ${file} (the spec's "brand" is a path relative to the spec file; run the Brand Kit session to make one)`);
  const t = readJson(file, 'brand kit');
  const obj = v => v && typeof v === 'object' && !Array.isArray(v) ? v : {};
  if (!obj(t).color && !obj(t).font) throw new Error(`brand kit ${file} is not a brand kit (it has no "color" or "font" block): point "brand" at Design/System/tokens.json`);
  if (!obj(t.color).bg || !obj(t.color).ink) throw new Error(`brand kit ${file} has no usable colors (it needs color.bg and color.ink): run the Brand Kit session again to lock the kit`);
  const dir = path.dirname(file), br = obj(t.brand), lg = obj(br.logo), font = obj(t.font);
  let col = t.color;
  if (spec.ground === 'reverse') {
    if (obj(br.reverse).bg && obj(br.reverse).ink) col = br.reverse;
    else notes.push('"ground": "reverse" was ignored: the brand kit has no reverse colors (brand.reverse with bg and ink)');
  }
  if (!obj(font.head).family && !obj(font.body).family) notes.push('the brand kit names no fonts: plain Georgia and Helvetica were used');
  const dark = (lum(toHex(col.bg || '')) ?? 1) < 0.18;
  const abs = p => p && typeof p === 'string' && !isWeb(p) ? path.resolve(dir, p) : p || undefined;
  const ff = r => { const v = (Array.isArray(obj(br.font_files)[r]) ? br.font_files[r] : []).map(f => ({ src: abs(obj(f).src), weight: obj(f).weight })); return v.length ? v : undefined; };
  const over = (b && typeof b === 'object') ? Object.fromEntries(Object.entries(b).filter(([k]) => k !== 'kit')) : {};
  checkBrand({ ...over }, 'the spec\'s "brand" (on top of the kit):', []);  // a bad value the spec sets is blamed on the spec
  return checkBrand({ name: br.name || t.name, display_font: obj(font.head).family, body_font: obj(font.body).family, head_weight: obj(font.head).weight,
    font_files: { display: ff('head'), body: ff('body') }, bg: col.bg, fg: col.ink, accent: col.accent, muted: col.muted, line: col.line,
    logo: abs(dark ? lg.on_dark : lg.on_light), mark: abs(dark ? lg.mark_on_dark : lg.mark_on_light),
    logo_trim: obj(lg.trim)[dark ? 'on_dark' : 'on_light'], mark_trim: obj(lg.trim)[dark ? 'mark_on_dark' : 'mark_on_light'], from_kit: file, ...over, source: 'kit' },
  `brand kit ${file}:`, notes);
}

// Where text may sit. Instagram's profile grid shows the center 3:4 of a post, so every word stays inside that crop
// with a 6% margin. Stories keep the top and bottom 250 px clear for the app's own bars and stickers.
function safeZone(layout, W, H) {
  if (layout === 'story') { const m = Math.round(W * MARGIN); return { left: m, right: W - m, top: STORY_BAND, bottom: H - STORY_BAND, rule: 'story: 6% at the sides, top and bottom 250 px clear' }; }
  const square = W === H;
  const cw = square ? W : Math.min(W, H * 3 / 4), x0 = (W - cw) / 2, m = Math.round(cw * MARGIN);
  return { left: Math.round(x0 + m), right: Math.round(x0 + cw - m), top: m, bottom: H - m, rule: square ? '1:1: 6% margin' : 'center 3:4 crop with a 6% margin' };
}

function pointNumerals(slides) {
  let k = 0;
  return slides.map(s => {
    if (s.kind !== 'point') return null;
    if (s.n === '' || s.n === false) return '';
    k++;
    return s.n ?? k;
  });
}

function accentTextUses(spec, layout) {
  const c = spec.copy || {}, uses = [], slides = spec.slides || [], frames = spec.frames || [];
  if ((layout === 'ig-card' || layout === 'fb-post') && c.kicker) uses.push('kicker');
  if (layout === 'story' && frames.some(f => f.kicker)) uses.push('kicker');
  if ([c.headline, ...slides.map(s => s.title), ...frames.map(f => f.title)].some(t => /\*[^*]+\*/.test(String(t || '')))) uses.push('headline emphasis');
  if (layout === 'ig-carousel') {
    const nums = pointNumerals(slides);
    if (slides.some(s => s.kind === 'hook' && (s.swipe ?? c.swipe ?? 'Swipe'))) uses.push('swipe hint');
    if (nums.some(x => x !== null && x !== '')) uses.push('point numerals');
    if (slides.some(s => s.kind === 'list' && (s.items || []).length)) uses.push('list numbers');
    if (slides.some(s => s.kind === 'quote')) uses.push('quote mark');
    if (slides.some(s => s.kind === 'cta' && s.sub)) uses.push('CTA line');
  }
  return uses;
}

function fontCss(brand, base) {
  const local = brand.font_files || {};
  const faces = (fam, v) => (Array.isArray(v) ? v : v ? [{ src: v }] : [])
    .map(f => `@font-face{font-family:"${fam}";src:url("${fileUrl(base, f.src)}");font-weight:${f.weight || '100 900'};font-display:block}`).join('');
  return faces(brand.display_font, local.display) + faces(brand.body_font, local.body);
}

// One image: a column inside the text box. Logo or name at the top, the content, then the footer.
function page(spec, base, W, H, box, top, content, foot, justify) {
  const b = spec.brand;
  const bg = b.bg, fg = b.fg, accent = b.accent, muted = b.muted || fg;
  const line = b.line || `color-mix(in srgb,${fg} 22%,${bg})`;
  // Text runs in its own direction (right to left for Arabic and Hebrew): dir="auto" on every text element.
  const df = `"${b.display_font || 'Georgia'}", Georgia, serif`, bf = `"${b.body_font || 'Helvetica'}", Helvetica, Arial, sans-serif`;
  return `<!doctype html><html><head><meta charset="utf-8"><style>${fontCss(b, base)}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:${W}px;height:${H}px;overflow:hidden;background:${bg}}
body{position:relative;color:${fg};font-family:${bf};text-wrap:pretty}
.d{font-family:${df};font-weight:${b.head_weight || 700};letter-spacing:-.01em;line-height:1.08;text-wrap:balance}
.acc,.hl{color:${accent}} .mut{color:${muted}}
[data-fit]{overflow-wrap:normal}
.box{position:absolute;left:${box.left}px;top:${box.top}px;width:${box.right - box.left}px;height:${box.bottom - box.top}px;display:flex;flex-direction:column}
.mid{flex:1;display:flex;flex-direction:column;justify-content:${justify}}
.foot{display:flex;align-items:center;justify-content:space-between;gap:24px;margin-top:36px;padding-top:28px;border-top:2px solid ${line};font-size:${MIN_PX}px;font-weight:600;line-height:1.25}
.foot [data-t=author]{flex:1;min-width:0;overflow-wrap:anywhere}
.foot [data-t=count]{flex:none;white-space:nowrap}
.swipe{display:inline-flex;align-items:center;gap:18px}
.swipe svg{width:1.4em;height:.8em;flex:none}
</style></head><body><div class="box" data-box>${top}<div class="mid">${content}</div>${foot}</div></body></html>`;
}

function topRow(spec, base) {
  const b = spec.brand;
  if (b.logo) return `<img data-safe="logo" src="${esc(fileUrl(base, b.logo))}" alt="""" style="${crop(b.logo_trim)}height:64px;width:auto;max-width:60%;object-fit:contain;object-position:left;align-self:flex-start;display:block;margin-bottom:40px">`;
  if (b.name) return `<div class="d" dir="auto" data-t="brand" data-fit="48,${MIN_PX}" style="letter-spacing:0;margin-bottom:40px">${esc(b.name)}</div>`;
  return '';
}

function cardHtml(spec, base, W, H, box) {
  const c = spec.copy || {}, b = spec.brand;
  const content = `${c.kicker ? `<div class="acc" dir="auto" data-t="kicker" data-fit="48,${MIN_PX}" style="font-weight:700;margin-bottom:28px">${esc(c.kicker)}</div>` : ''}
    <div class="d" dir="auto" data-t="headline" data-head data-fit="132,${HEAD_MIN_PX}" style="line-height:1.05">${rich(c.headline)}</div>
    ${c.sub ? `<div class="mut" dir="auto" data-t="sub" data-fit="52,${MIN_PX}" style="margin-top:32px;line-height:1.3">${esc(c.sub)}</div>` : ''}`;
  const mk = 80;
  const foot = c.author || b.mark ? `<div class="foot">${c.author ? `<div class="mut" dir="auto" data-t="author">${esc(c.author)}</div>` : '<span></span>'}
    ${b.mark ? `<img data-safe="mark" src="${esc(fileUrl(base, b.mark))}" alt="""" style="${crop(b.mark_trim)}height:${mk}px;width:${mk}px;object-fit:contain;flex:none">` : ''}</div>` : '';
  return page(spec, base, W, H, box, topRow(spec, base), content, foot, 'flex-end');
}

function slideHtml(spec, base, W, H, box, s, i, n, numeral) {
  const c = spec.copy || {};
  let body = '';
  if (s.kind === 'hook') {
    const swipe = s.swipe ?? c.swipe ?? 'Swipe';
    const arrow = '<svg viewBox="0 0 56 32" aria-hidden="true"><path d="M2 16h48M36 3l15 13-15 13" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    body = `<div class="d" dir="auto" data-t="s${i}.title" data-head data-fit="128,${HEAD_MIN_PX + 8}">${rich(s.title)}</div>${s.sub ? `<div class="mut" dir="auto" data-t="s${i}.sub" data-fit="56,${MIN_PX}" style="margin-top:40px;line-height:1.3">${esc(s.sub)}</div>` : ''}${swipe ? `<div class="acc swipe" dir="auto" data-t="s${i}.swipe" style="margin-top:56px;font-size:44px;font-weight:700"><span>${esc(swipe)}</span>${arrow}</div>` : ''}`;
  } else if (s.kind === 'point') {
    const num = numeral ?? '';
    body = `${num !== '' ? `<div class="acc d" dir="auto" data-t="s${i}.n" style="font-size:120px;line-height:1;margin-bottom:28px">${esc(num)}</div>` : ''}<div class="d" dir="auto" data-t="s${i}.title" data-head data-fit="96,${HEAD_MIN_PX}">${rich(s.title)}</div>${s.body ? `<div dir="auto" data-t="s${i}.body" data-fit="56,${MIN_PX}" style="margin-top:32px;line-height:1.35">${esc(s.body)}</div>` : ''}`;
  } else if (s.kind === 'list') {
    body = `<div class="d" dir="auto" data-t="s${i}.title" data-head data-fit="84,${HEAD_MIN_PX}" style="margin-bottom:44px">${rich(s.title)}</div>${(s.items || []).map((it, k) => `<div dir="auto" data-t="s${i}.item${k}" data-fit="56,${MIN_PX}" style="display:flex;gap:26px;margin-bottom:30px;line-height:1.25"><span class="acc" style="font-weight:800">${k + 1}</span><span>${esc(it)}</span></div>`).join('')}`;
  } else if (s.kind === 'quote') {
    body = `<div class="acc d" data-safe="quote mark" style="font-size:150px;line-height:.6;margin-bottom:10px">“</div><div class="d" dir="auto" data-t="s${i}.quote" data-head data-fit="84,${HEAD_MIN_PX}" style="font-weight:600">${esc(s.quote)}</div>${s.who ? `<div class="mut" dir="auto" data-t="s${i}.who" data-fit="44,${MIN_PX}" style="margin-top:40px">${esc(s.who)}</div>` : ''}`;
  } else {
    body = `<div class="d" dir="auto" data-t="s${i}.title" data-head data-fit="108,${HEAD_MIN_PX}">${rich(s.title)}</div>${s.sub ? `<div class="acc" dir="auto" data-t="s${i}.sub" data-fit="56,${MIN_PX}" style="margin-top:40px;font-weight:700;line-height:1.3">${esc(s.sub)}</div>` : ''}`;
  }
  const who = c.author || spec.brand.name || '';
  const foot = `<div class="foot mut">${who ? `<span dir="auto" data-t="author">${esc(who)}</span>` : '<span></span>'}<span dir="auto" data-t="count">${i} / ${n}</span></div>`;
  return page(spec, base, W, H, box, topRow(spec, base), body, foot, s.kind === 'hook' || s.kind === 'cta' || s.kind === 'quote' ? 'center' : 'flex-start');
}

function frameHtml(spec, base, W, H, box, f, i) {
  const content = `${f.kicker ? `<div class="acc" dir="auto" data-t="f${i}.kicker" data-fit="52,${MIN_PX}" style="font-weight:700;margin-bottom:32px">${esc(f.kicker)}</div>` : ''}
    <div class="d" dir="auto" data-t="f${i}.title" data-head data-fit="128,${HEAD_MIN_PX + 8}">${rich(f.title)}</div>
    ${f.body ? `<div dir="auto" data-t="f${i}.body" data-fit="60,${MIN_PX}" style="margin-top:40px;line-height:1.3">${esc(f.body)}</div>` : ''}`;
  return page(spec, base, W, H, box, topRow(spec, base), content, '', 'center');
}

async function load(pg, html, outDir) {
  const tmp = path.join(outDir, `.render-${process.pid}.html`);
  fs.writeFileSync(tmp, html);
  await pg.goto(pathToFileURL(path.resolve(tmp)).href, { waitUntil: 'load', timeout: 30000 }).catch(() => {});
  await pg.evaluate(() => document.fonts.ready);
  fs.rmSync(tmp, { force: true });
}

async function fitAndCheck(pg, zone, families) {
  return pg.evaluate(({ zone, MIN_PX, HEAD_MIN_PX, families }) => {
    const overflow = [], small = [], outside = [], tiny = [], broken = [], longBy = [], text = {};
    // Shrink the text block that is largest relative to its own maximum, two pixels at a time, until the box fits and
    // no word is wider than its line. Measured from the top: content pushed to the bottom or the center would hide its
    // overflow above the box.
    const box = document.querySelector('[data-box]'), els = [...document.querySelectorAll('[data-fit]')];
    const mid = box.querySelector('.mid'), jc = mid.style.justifyContent;
    mid.style.justifyContent = 'flex-start';
    for (const el of els) {
      const [max, min0] = el.dataset.fit.split(',').map(Number);
      el._max = max; el._min = Math.max(min0, el.hasAttribute('data-head') ? HEAD_MIN_PX : MIN_PX); el._size = max; el.style.fontSize = max + 'px';
    }
    const wide = e => e.scrollWidth > e.clientWidth + 1;
    const boxFits = () => box.scrollHeight <= box.clientHeight + 1 && box.scrollWidth <= box.clientWidth + 1;
    const fits = () => boxFits() && !els.some(wide);
    const tall = () => box.scrollHeight > box.clientHeight + 1;
    for (let n = 0; n < 600 && !fits(); n++) {
      // A word too wide for its line shrinks only its own block. Otherwise, while the box is too tall, the block largest
      // relative to its maximum shrinks; never the brand name, so it keeps one size on every slide of a carousel.
      let pool = els.filter(e => wide(e) && e._size > e._min);
      if (!pool.length && tall()) pool = els.filter(e => e.dataset.t !== 'brand' && e._size > e._min);
      const cand = pool.sort((x, y) => y._size / y._max - x._size / x._max)[0];
      if (!cand) break;
      cand._size -= 2; cand.style.fontSize = cand._size + 'px';
    }
    // A word still wider than its line at the smallest size is broken where it must be (so it stays on the image) and FAILs.
    for (const e of els) if (wide(e)) { broken.push(e.dataset.t); e.style.overflowWrap = 'anywhere'; }
    // Headline lines: a balanced headline can strand a short word ("Your / first line / ...", "... / the / sorting.").
    // A line is stranded when it holds one word of at most 3 letters, or the first line holds one word of at most 4.
    // Then plain wrapping is tried, at full width and in a slightly narrower column, and the first that strands no word,
    // needs no more lines and still fits is kept.
    const lines = el => {
      const out = [], w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      for (let t = w.nextNode(); t; t = w.nextNode())
        for (const m of t.data.matchAll(/\S+/g)) {
          const r = document.createRange(); r.setStart(t, m.index); r.setEnd(t, m.index + m[0].length);
          const top = r.getClientRects()[0]?.top;
          if (top == null) continue;
          let l = out.find(x => Math.abs(x.top - top) < 2);
          if (!l) out.push(l = { top, words: 0, letters: 0 });
          l.words++; l.letters += (m[0].match(/[\p{L}\p{N}]/gu) || []).length;
        }
      return out;
    };
    const stranded = ls => ls.length > 1 && ls.some((l, k) => l.words === 1 && l.letters <= (k === 0 ? 4 : 3));
    for (const el of document.querySelectorAll('[data-head]')) {
      const before = lines(el);
      if (!stranded(before)) continue;
      const full = el.getBoundingClientRect().width, rtl = getComputedStyle(el).direction === 'rtl';
      let ok = false;
      for (let k = 0; k <= 20 && !ok && !(k && rtl); k++) {
        el.style.textWrap = 'wrap'; el.style.maxWidth = k ? Math.round(full * (1 - k * 0.02)) + 'px' : '';
        const now = lines(el);
        ok = now.length <= before.length && !stranded(now) && boxFits();
      }
      if (!ok) { el.style.textWrap = ''; el.style.maxWidth = ''; }
    }
    if (!boxFits()) overflow.push(...els.map(e => e.dataset.t));
    mid.style.justifyContent = jc;
    for (const e of els) if (e._size <= e._min && e._size < e._max) small.push(e.dataset.t);
    for (const el of document.querySelectorAll('[data-t], [data-safe]')) {
      const r = el.getBoundingClientRect();
      if (r.width === 0) continue;
      const name = el.dataset.t || el.dataset.safe;
      if (r.left < zone.left - 1 || r.right > zone.right + 1 || r.top < zone.top - 1 || r.bottom > zone.bottom + 1) outside.push(name);
      if (!el.dataset.t) continue;
      text[el.dataset.t] = el.textContent.trim();
      const px = parseFloat(getComputedStyle(el).fontSize), need = el.hasAttribute('data-head') ? HEAD_MIN_PX : MIN_PX;
      if (px < need - 0.5) tiny.push(`${el.dataset.t} ${Math.round(px)} px`);
      if (el.dataset.t === 'author' && r.height > 2.5 * parseFloat(getComputedStyle(el).lineHeight)) longBy.push(Math.round(r.height / parseFloat(getComputedStyle(el).lineHeight)));
    }
    // Every declared brand family must have loaded: a loaded FontFace with no face in error, or (a font installed on this
    // computer) text that measures differently from the generic fallbacks.
    const unq = f => f.replace(/^["']|["']$/g, '');
    const faces = [...document.fonts];
    const cv = document.createElement('canvas').getContext('2d');
    const width = font => { cv.font = font; return cv.measureText('Hamburgefonstiv 0123456789 WMQ').width; };
    const installed = fam => ['monospace', 'serif', 'sans-serif'].some(g => width(`72px "${fam}", ${g}`) !== width(`72px ${g}`));
    const missing = [];
    for (const { family, local } of families) {
      const mine = faces.filter(f => unq(f.family) === family);
      const errored = mine.filter(f => f.status === 'error').length;
      const loaded = mine.some(f => f.status === 'loaded');
      if (local ? (errored || !loaded) : !installed(family)) missing.push(family + (errored ? ` (${errored} file(s) failed)` : ''));
    }
    return { overflow, small, outside, tiny, broken, longBy, text, missingFonts: missing };
  }, { zone, MIN_PX, HEAD_MIN_PX, families });
}

// The image's own header says how big it is: a PNG's IHDR chunk, or a JPEG's start-of-frame marker.
function imageSize(file) {
  const b = fs.readFileSync(file);
  if (b.length > 24 && b.toString('ascii', 12, 16) === 'IHDR') return [b.readUInt32BE(16), b.readUInt32BE(20)];
  if (b[0] !== 0xff || b[1] !== 0xd8) return null;
  for (let i = 2; i + 9 < b.length;) {
    if (b[i] !== 0xff) return null;
    const m = b[i + 1], len = b.readUInt16BE(i + 2);
    if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    i += 2 + len;
  }
  return null;
}

// The files a spec writes: <id>.png or <id>_01.png ... (or .jpg), each possibly as .FAILED.png, and <id>.report.json.
function removeOld(outDir, id) {
  const mine = new RegExp(`^${id}(_\\d{2})?(\\.FAILED)?\\.(png|jpg)$|^${id}\\.report\\.json$`);
  let n = 0;
  for (const f of fs.readdirSync(outDir)) if (mine.test(f)) { fs.rmSync(path.join(outDir, f), { force: true }); n++; }
  return n;
}
// Every file is first written under a hidden temporary name and renamed when the spec is done.
const part = (outDir, name) => path.join(outDir, `.render-${process.pid}-${name}.part`);

async function renderOne(browser, specPath, outDir, seen, job) {
  const spec = readJson(specPath, 'spec');
  const id = spec && typeof spec === 'object' && !Array.isArray(spec) ? idOf(spec, specPath) : null;
  if (id && seen.has(id.toLowerCase())) throw new Error(`another spec in this run already wrote the images named "${id}": give each spec its own "id", so one does not overwrite the other`);
  job.id = id;
  checkSpec(spec);
  const base = path.dirname(path.resolve(specPath));
  const layout = spec.layout;
  if (!SIZES[layout]) throw new Error(`layout must be one of ${Object.keys(SIZES).join(', ')}`);
  const ratio = layout === 'story' ? '9:16' : (spec.ratio || Object.keys(SIZES[layout])[0]);
  if (!SIZES[layout][ratio]) throw new Error(`ratio for ${layout} must be one of ${Object.keys(SIZES[layout]).join(', ')}`);
  const [W, H] = SIZES[layout][ratio];
  const ext = spec.format === 'jpg' ? 'jpg' : 'png';
  const notes = [];
  const b = spec.brand = resolveBrand(spec, base, notes);
  b.bg = b.bg || '#0f1424'; b.fg = b.fg || onColor(b.bg); b.accent = b.accent || '#f97316';
  if (layout === 'ig-carousel' && !(spec.slides || []).length) throw new Error('an ig-carousel needs "slides"');
  if (layout === 'story' && !(spec.frames || []).length) throw new Error('a story needs "frames"');
  const zone = safeZone(layout, W, H);
  const inset = spec.inset || null;
  const pad = Math.round(W * 0.025);
  const box = inset ? { left: inset[3], right: W - inset[1], top: inset[0], bottom: H - inset[2] }
    : { left: zone.left + pad, right: zone.right - pad, top: zone.top + pad, bottom: zone.bottom - pad };
  const report = { id, layout, ratio, format: ext, size: [W, H], title: spec.title ?? null, alt: spec.alt ?? null,
    brand_source: b.source, brand: { kit: b.from_kit || null, bg: b.bg, fg: b.fg, accent: b.accent, muted: b.muted || null, display_font: b.display_font || null, body_font: b.body_font || null },
    safe_area: zone, images: [], files: [], checks: [], warnings: notes, blocked: [] };
  if (b.source !== 'kit') report.warnings.push('no brand kit: this image uses ' + (b.source === 'spec' ? 'the colors and fonts typed into the spec' : 'a plain default look') + '. Set "brand" to the path of Design/System/tokens.json once the Brand Kit session has run');
  const fail = what => report.checks.push({ check: what, result: 'FAIL' });
  for (const [what, file] of [['logo', b.logo], ['mark', b.mark]]) {
    if (file && isWeb(file)) fail(`${what} file found (${file} is a web address; web addresses are not allowed: save the file on this computer and give its path)`);
    else if (file && !fs.existsSync(path.resolve(base, file))) fail(`${what} file found (nothing at ${path.resolve(base, file)}; paths are relative to the spec file)`);
  }
  for (const f of [...[].concat((b.font_files || {}).display || []), ...[].concat((b.font_files || {}).body || [])])
    if (isWeb(f.src ?? f)) fail(`brand font files are on this computer (${f.src ?? f} is a web address; web addresses are not allowed: save the font file on this computer)`);
  const cr = contrast(b.fg, b.bg);
  report.checks.push({ check: 'text contrast at least 4.5', result: cr != null && cr >= 4.5 ? 'pass' : 'FAIL', detail: cr });
  const accentUses = accentTextUses(spec, layout);
  for (const [name, col, uses] of [['accent', b.accent, accentUses], ['muted', b.muted, ['byline, sub-lines and slide count']]]) {
    if (!col) continue;
    const r = contrast(col, b.bg);
    const fails = r == null || (r < 3 && uses.length > 0);
    report.checks.push({ check: `${name} contrast` + (uses.length ? ` at least 3 (it carries the ${uses.join(', ')})` : ''), result: fails ? 'FAIL' : 'pass', detail: r });
    if (fails) report.warnings.push(`${name} ${col} on ${b.bg} is ${r}:1, below 3:1, and it carries text: pick a stronger ${name}`);
    else if (r < 3) report.warnings.push(`${name} ${col} on ${b.bg} is ${r}:1, below 3:1: fine for bars only`);
  }
  const families = [[b.display_font, (b.font_files || {}).display], [b.body_font, (b.font_files || {}).body]]
    .filter(([f]) => f).map(([family, files]) => ({ family, local: !!(Array.isArray(files) ? files.length : files) }))
    .filter((x, k, all) => all.findIndex(y => y.family === x.family) === k);

  // What each image must say: a headline (or a quote, or list items). A headline over about 12 words is a note.
  const has = v => String(v ?? '').replace(/\*/g, '').trim() !== '';
  let frames = [], items = [];
  if (layout === 'ig-carousel') {
    const slides = spec.slides;
    const nums = pointNumerals(slides);
    frames = slides.map((s, i) => slideHtml(spec, base, W, H, box, s, i + 1, slides.length, nums[i]));
    items = slides.map((s, i) => {
      const kind = s.kind || 'cta', head = kind === 'quote' ? s.quote : s.title;
      const empty = kind === 'list' ? !has(s.title) || !(s.items || []).some(has) : !has(head);
      return { n: i + 1, kind, alt: s.alt ?? null, head, empty: empty && (kind === 'list' ? 'a title and at least one item' : kind === 'quote' ? 'a quote' : 'a title') };
    });
    if (slides.length > 20) fail(`slide count (${slides.length}; Instagram takes at most 20)`);
    else if (slides.length < 6 || slides.length > 10) report.warnings.push(`${slides.length} slides; 6 to 10 is the default, and scheduling through GoHighLevel takes at most 10`);
    const s2 = slides[1];
    // A continuation starts with an ellipsis, "Continued" or "and", or with a lowercase letter ("so here is the rest").
    // A full sentence or question that starts with "So" or "But" stands on its own.
    const t2 = String(s2?.title ?? s2?.quote ?? '').replace(/\*/g, '').trim();
    if (s2 && (!t2 || /^(\.\.\.|…|cont(inued|\.)|and\b)/i.test(t2) || /^\p{Ll}/u.test(t2)))
      fail('slide 2 stands on its own (Instagram may show slide 2 first: give it its own headline, not a continuation)');
  } else if (layout === 'story') {
    frames = spec.frames.map((f, i) => frameHtml(spec, base, W, H, box, f, i + 1));
    items = spec.frames.map((f, i) => ({ n: i + 1, kind: 'frame', alt: f.alt ?? null, head: f.title, empty: !has(f.title) && 'a title' }));
  } else {
    frames = [cardHtml(spec, base, W, H, box)];
    items = [{ n: 1, kind: layout, alt: spec.alt ?? null, head: (spec.copy || {}).headline, empty: !has((spec.copy || {}).headline) && 'copy.headline' }];
  }
  const many = frames.length > 1 || layout === 'ig-carousel' || layout === 'story';
  for (const it of items) {
    const tag = many ? `${layout === 'story' ? 'frame' : 'slide'} ${it.n}: ` : '';
    if (it.empty) fail(`${tag}has something to say (it is blank: add ${it.empty})`);
    if (!String(it.alt || '').trim()) report.warnings.push(`${tag}no alt text: add "alt" (what the image says and shows), to paste in when posting`);
    if (it.kind !== 'quote' && words(it.head) > HEAD_WORDS) report.warnings.push(`${tag}headline has ${words(it.head)} words; about ${HEAD_WORDS} or fewer reads best on a phone: consider cutting it, or splitting it over two slides`);
  }

  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  await ctx.route('**/*', r => { const u = r.request().url(); if (/^(file|data):/i.test(u)) return r.continue(); report.blocked.push(u); return r.abort(); });
  const pg = await ctx.newPage();
  for (let i = 0; i < frames.length; i++) {
    await load(pg, frames[i], outDir);
    const res = await fitAndCheck(pg, zone, families);
    const tag = many ? `${layout === 'story' ? 'frame' : 'slide'} ${i + 1}: ` : '';
    if (res.overflow.length) fail(`${tag}text fits (${res.overflow.join(', ')})`);
    if (res.broken.length) fail(`${tag}no word wider than its line (${res.broken.join(', ')}: a word had to be broken without a hyphen; shorten it, or split it with a hyphen)`);
    if (res.longBy.length) fail(`${tag}byline fits on 2 lines (it takes ${res.longBy[0]}: shorten copy.author)`);
    if (res.outside.length) fail(`${tag}text inside the safe area, ${zone.rule} (${res.outside.join(', ')})`);
    if (res.tiny.length) fail(`${tag}type size readable on a phone (${res.tiny.join(', ')})`);
    if (res.small.length) report.warnings.push(`${tag}at minimum size: ${res.small.join(', ')} (consider shorter copy)`);
    if (res.missingFonts.length) fail(`${tag}brand fonts loaded (${res.missingFonts.join(', ')} did not load and a fallback was used: check the font_files paths, or install the font on this computer)`);
    const name = many ? `${id}_${String(i + 1).padStart(2, '0')}.${ext}` : `${id}.${ext}`, tmp = part(outDir, name);
    job.temps.push(tmp);
    fs.writeFileSync(tmp, await pg.screenshot(ext === 'jpg' ? { type: 'jpeg', quality: 80 } : {}));
    const got = imageSize(tmp);
    report.checks.push({ check: `${tag}exact pixel size ${W}x${H}`, result: got && got[0] === W && got[1] === H ? 'pass' : 'FAIL', detail: got });
    report.images.push({ file: name, n: items[i].n, kind: items[i].kind, alt: items[i].alt });
  }
  await ctx.close();
  if (report.blocked.length) fail(`only local files loaded (blocked: ${[...new Set(report.blocked)].join(', ')})`);
  report.result = report.checks.some(c => c.result === 'FAIL') ? 'FAIL' : 'PASS';
  // Only now do the files get their final names: the older files of this id go first, and a failed image is named
  // .FAILED.png, so nothing that collects finished images picks it up.
  removeOld(outDir, id);
  report.images.forEach((im, k) => {
    if (report.result === 'FAIL') im.file = im.file.replace(/\.(png|jpg)$/, '.FAILED.$1');
    fs.renameSync(job.temps[k], path.join(outDir, im.file));
  });
  report.files = report.images.map(im => im.file);
  const rp = part(outDir, `${id}.report.json`);
  job.temps.push(rp);
  fs.writeFileSync(rp, JSON.stringify(report, null, 1));
  fs.renameSync(rp, path.join(outDir, `${id}.report.json`));
  return report;
}

async function main() {
  const args = process.argv.slice(2), specs = [];
  let outDir = 'social/renders';
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--out') outDir = args[++i];
    else if (args[i].startsWith('--')) { console.error(`unknown option ${args[i]}\nusage: node render_social.mjs spec.json [...] --out dir`); process.exit(2); }
    else specs.push(args[i]);
  }
  if (!specs.length || !outDir) { console.error('usage: node render_social.mjs spec.json [...] --out dir'); process.exit(2); }
  fs.mkdirSync(outDir, { recursive: true });
  // Temporary files left by a run that was stopped (its process is gone) are removed.
  const alive = pid => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
  for (const f of fs.readdirSync(outDir)) {
    const m = /^\.render-(\d+)[.-]/.exec(f);
    if (m && +m[1] !== process.pid && !alive(+m[1])) fs.rmSync(path.join(outDir, f), { force: true });
  }
  const browser = await launch(loadPlaywright());
  let bad = 0, refused = 0;
  const seen = new Set();
  // One spec that cannot be rendered is reported and the others still render.
  for (const s of specs) {
    let r;
    const job = { id: null, temps: [] };
    try { r = await renderOne(browser, s, outDir, seen, job); } catch (e) {
      // A refused spec leaves no older images of its id behind, so they are not taken for this version.
      const gone = job.id ? removeOld(outDir, job.id) : 0;
      console.log(`REFUSED  ${s}: ${e.message || e}${gone ? `\n   note the older images and report of "${job.id}" in ${outDir} were removed (${gone} files), so they are not taken for this version` : ''}`);
      refused++; continue;
    } finally { for (const t of job.temps) fs.rmSync(t, { force: true }); }
    seen.add(r.id.toLowerCase());
    console.log(`${r.result}  ${r.id} (${r.layout} ${r.size[0]}x${r.size[1]}): ${r.files.join(', ')}${r.checks.filter(c => c.result === 'FAIL').map(c => '\n   FAIL ' + c.check).join('')}${r.warnings.map(w => '\n   note ' + w).join('')}`);
    if (r.result === 'FAIL') bad++;
  }
  await browser.close();
  process.exit(refused ? 2 : bad ? 1 : 0);
}

main().catch(e => { console.error(e.message || e); process.exit(2); });
