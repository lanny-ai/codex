import React from 'react';
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { BrandFonts } from './Fonts.jsx';
import { useFit } from './useFit.js';
import { SAFE_VIDEO, safeBox, brandColors, displayFont, bodyFont, rgba } from './shared.js';

// Name and title over the member's footage. Transparent everywhere except the plate itself.
// Slides in, holds, slides out. Sits at the bottom of the video safe zone, raised by
// caption_reserve_px when captions run at the same time so the two never stack.
export function LowerThird({ ratio = '9x16', brand = {}, fontCss, families, lower_third: l = {} }) {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const { W, H, bottom, side } = safeBox(ratio, SAFE_VIDEO);
  const { bg, fg, accent } = brandColors(brand);
  const reserve = l.caption_reserve_px ?? Math.round(H * .13);
  const [nameRef, nameSize] = useFit(W > H ? 60 : 64, 40, 'lower_third.name', [l.name, ratio]);

  const inS = spring({ frame, fps, config: { damping: 20, stiffness: 120 } });
  const outStart = durationInFrames - Math.round(.5 * fps);
  const out = interpolate(frame, [outStart, durationInFrames - 1], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic) });
  const x = (1 - inS) * -(W * .9) + out * -(W * .9);
  const titleIn = interpolate(frame, [.25 * fps, .6 * fps], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) * (1 - out);
  const bar = interpolate(frame, [0, .45 * fps], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic) });

  return (
    <AbsoluteFill style={{ backgroundColor: 'transparent', fontFamily: bodyFont(brand), WebkitFontSmoothing: 'antialiased' }}>
      <BrandFonts css={fontCss} families={families} />
      <div data-safe style={{ position: 'absolute', left: side, right: side, bottom: bottom + reserve, height: Math.round(H * .2), display: 'flex', flexDirection: 'column', justifyContent: 'flex-end' }}>
        <div style={{ position: 'relative', alignSelf: 'flex-start', maxWidth: '100%', transform: `translateX(${x}px)`, display: 'flex' }}>
          <div style={{ width: 12, background: accent, transform: `scaleY(${bar})`, transformOrigin: 'bottom', flex: 'none', borderRadius: '6px 0 0 6px' }} />
          <div style={{ position: 'relative', background: rgba(bg, .9), color: fg, padding: '20px 32px 22px 26px', borderRadius: '0 14px 14px 0', minWidth: 0, overflow: 'hidden' }}>
            <div ref={nameRef} style={{ fontFamily: displayFont(brand), fontWeight: 700, fontSize: nameSize, lineHeight: 1.08, whiteSpace: 'nowrap' }}>{l.name}</div>
            {l.title ? <div style={{ fontSize: Math.round(nameSize * .58), lineHeight: 1.25, marginTop: 6, color: accent, fontWeight: 600, opacity: titleIn }}>{l.title}</div> : null}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
}
