import React from 'react';
import { AbsoluteFill, Easing, Img, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { BrandFonts } from './Fonts.jsx';
import { useFit } from './useFit.js';
import { SAFE_CARD, safeBox, brandColors, displayFont, bodyFont, onColor, rgba } from './shared.js';

// The end card: the ask as the headline, the URL, the button label, an optional photo inset, and the
// logo or brand name. Everything is in by INTRO seconds and then holds still (at least 2.5 s), so the
// last frame reads exactly like the still card render_static.mjs makes today.
export const INTRO = 1.3;

// *words* in the headline take the accent color, as in the brand kit's sample headline.
function Words({ text, accent, frame, fps, start }) {
  const parts = String(text || '').split(/(\*[^*]+\*)/).filter(Boolean);
  let i = 0;
  return parts.flatMap((p, pi) => {
    const hot = p.startsWith('*') && p.endsWith('*');
    return p.replace(/^\*|\*$/g, '').split(/(\s+)/).filter(Boolean).map((w, wi) => {
      if (/^\s+$/.test(w)) return w;
      const k = i++;
      const s = spring({ frame: frame - start * fps - k * 2.2, fps, config: { damping: 200 }, durationInFrames: 14 });
      return <span key={pi + '-' + wi} style={{ display: 'inline-block', opacity: s, transform: `translateY(${(1 - s) * 40}px)`, color: hot ? accent : undefined }}>{w}</span>;
    });
  });
}

export function EndCard({ ratio = '9x16', brand = {}, fontCss, families, end_card: c = {} }) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { W, H, top, bottom, side } = safeBox(ratio, SAFE_CARD);
  const tall = H / W > 1.5;
  const { bg, fg, accent, muted } = brandColors(brand);
  const [hookRef, hookSize] = useFit(tall ? 110 : 96, 56, 'end_card.hook', [c.hook, c.sub, c.url, ratio]);

  const t = f => frame / fps - f; // seconds since f
  const ease = (from, len) => interpolate(frame, [from * fps, (from + len) * fps], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });
  const sweep = ease(0, .7);
  const brandIn = ease(.15, .5);
  const subIn = ease(.75, .45);
  const urlIn = ease(.85, .45);
  const ctaIn = spring({ frame: frame - .9 * fps, fps, config: { damping: 12, stiffness: 140 } });
  const insetIn = spring({ frame: frame - .6 * fps, fps, config: { damping: 18 } });
  // a slow glow on the button while the card holds, so the eye lands on the ask
  const glow = t(INTRO) > 0 ? .35 + .25 * Math.sin(t(INTRO) * Math.PI * 1.2) : 0;

  const onAccent = onColor(accent);
  const mark = brand.logo
    ? <Img src={brand.logo} style={{ height: 64, width: 'auto', maxWidth: '60%', objectFit: 'contain' }} />
    : <div style={{ fontFamily: displayFont(brand), fontWeight: 700, fontSize: 34, display: 'flex', alignItems: 'center', gap: 12 }}>
        <i style={{ width: 16, height: 16, borderRadius: 4, background: accent, display: 'inline-block' }} />{brand.name}
      </div>;

  return (
    <AbsoluteFill style={{ background: bg, color: fg, fontFamily: bodyFont(brand), WebkitFontSmoothing: 'antialiased', overflow: 'hidden' }}>
      <BrandFonts css={fontCss} families={families} />
      {/* decoration: an accent band that sweeps in from the left, and a soft ring behind the headline */}
      {/* the band sits in the top margin, above the safe zone, so it never touches the logo */}
      <div style={{ position: 'absolute', left: 0, top: Math.round(top * .45), height: Math.round(Math.min(H * .012, top * .25)), width: W * .42 * sweep, background: accent }} />
      <div style={{ position: 'absolute', right: -W * .18, bottom: H * .08, width: W * .62, height: W * .62, borderRadius: '50%', border: `${Math.round(W * .03)}px solid ${rgba(accent, .14)}`, transform: `scale(${.8 + .2 * sweep})`, opacity: sweep }} />
      <div data-safe style={{ position: 'absolute', top, bottom, left: side, right: side, padding: `0 ${Math.round(W * .025)}px`, display: 'flex', flexDirection: 'column', gap: tall ? 30 : 26 }}>
        <header style={{ opacity: brandIn, transform: `translateY(${(1 - brandIn) * -16}px)` }}>{mark}</header>
        <main style={{ position: 'relative', flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: tall ? 30 : 24, minHeight: 0 }}>
          <h1 ref={hookRef} style={{ margin: 0, fontFamily: displayFont(brand), fontWeight: 700, lineHeight: 1.04, letterSpacing: '-.01em', fontSize: hookSize, textWrap: 'balance' }}>
            <Words text={c.hook} accent={accent} frame={frame} fps={fps} start={.25} />
          </h1>
          {c.sub ? <p style={{ margin: 0, fontSize: tall ? 42 : 36, lineHeight: 1.28, opacity: .92 * subIn, transform: `translateY(${(1 - subIn) * 20}px)` }}>{c.sub}</p> : null}
          {c.url ? <p style={{ margin: 0, fontSize: 34, fontWeight: 700, color: accent, letterSpacing: '.01em', opacity: urlIn, transform: `translateY(${(1 - urlIn) * 20}px)` }}>{c.url}</p> : null}
        </main>
        <footer style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', gap: 24 }}>
          {c.cta ? <div style={{ background: accent, color: onAccent, fontWeight: 700, fontSize: 36, lineHeight: 1, padding: '24px 34px', borderRadius: 18, whiteSpace: 'nowrap', flex: 'none', transform: `scale(${Math.max(0, ctaIn)})`, transformOrigin: 'left center', boxShadow: `0 0 ${40 * glow}px ${rgba(accent, glow)}` }}>
            {c.cta}<span aria-hidden="true"> →</span></div> : <span />}
          {c.inset?.src ? <figure style={{ margin: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, flex: 'none', opacity: insetIn, transform: `translateX(${(1 - insetIn) * 80}px)` }}>
            <Img src={c.inset.src} style={{ width: tall ? 220 : 180, height: tall ? 220 : 180, borderRadius: '50%', objectFit: 'cover', border: `6px solid ${accent}` }} />
            {c.inset.caption ? <figcaption style={{ fontSize: 24, fontWeight: 600, textAlign: 'center', maxWidth: 280, color: muted }}>{c.inset.caption}</figcaption> : null}
          </figure> : null}
        </footer>
      </div>
    </AbsoluteFill>
  );
}
