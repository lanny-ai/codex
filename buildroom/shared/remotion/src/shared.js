// Sizes, safe zones and color helpers shared by the three compositions.
// The numbers match the existing pipeline so a Remotion layer lands where a still card or a burned
// caption would: SAFE_CARD is render_static.mjs's SAFE (end cards), SAFE_VIDEO is videolib.py's SAFE
// (captions and anything else laid over footage). Change them there first, then here.

export const RATIOS = { '1x1': [1080, 1080], '4x5': [1080, 1350], '9x16': [1080, 1920], '16x9': [1920, 1080] };
export const SAFE_CARD = { '1x1': { t: .055, b: .055, s: .055 }, '4x5': { t: .05, b: .05, s: .055 }, '9x16': { t: .14, b: .35, s: .06 }, '16x9': { t: .06, b: .1, s: .05 } };
export const SAFE_VIDEO = { '1x1': { t: .055, b: .07, s: .055 }, '4x5': { t: .05, b: .08, s: .055 }, '9x16': { t: .14, b: .35, s: .06 }, '16x9': { t: .06, b: .1, s: .05 } };

export const safeBox = (ratio, table) => {
  const [W, H] = RATIOS[ratio] || RATIOS['9x16'];
  const s = (table || SAFE_CARD)[ratio] || SAFE_CARD['9x16'];
  return { W, H, top: Math.round(H * s.t), bottom: Math.round(H * s.b), side: Math.round(W * s.s) };
};

function lum(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || ''); if (!m) return null;
  const n = parseInt(m[1], 16);
  const ch = [n >> 16 & 255, n >> 8 & 255, n & 255].map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; });
  return .2126 * ch[0] + .7152 * ch[1] + .0722 * ch[2];
}
export const contrast = (a, b) => { const x = lum(a), y = lum(b); if (x == null || y == null) return null; return +(((Math.max(x, y) + .05) / (Math.min(x, y) + .05)).toFixed(2)); };
export const onColor = bg => (contrast('#111111', bg) ?? 0) >= (contrast('#ffffff', bg) ?? 0) ? '#111111' : '#ffffff';
export const rgba = (hex, a) => { const n = parseInt(String(hex || '#000000').replace('#', ''), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };

export const brandColors = (b = {}) => ({
  bg: b.bg || '#0f1424', fg: b.fg || '#f4f6fa', accent: b.accent || '#f97316', muted: b.muted || '#a9b2c6',
});
export const displayFont = b => `"${b?.display_font || 'Georgia'}", Georgia, "Times New Roman", serif`;
export const bodyFont = b => `"${b?.body_font || 'Helvetica Neue'}", "Helvetica Neue", Arial, sans-serif`;
