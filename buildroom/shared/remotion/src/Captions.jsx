import React from 'react';
import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { BrandFonts } from './Fonts.jsx';
import { SAFE_VIDEO, safeBox, brandColors, bodyFont, onColor, rgba } from './shared.js';

// Word-by-word captions from transcribe.py's word timings. render.mjs groups the words into cues of
// at most two lines (the same rules as videolib.caption_lines, simplified); here each cue pops in and
// the word being spoken is set on an accent highlight. Margins match the burned captions in
// assemble_video.py (bottom: the safe zone plus 24 px; sides: the safe zone plus 20 px).
export function Captions({ ratio = '9x16', brand = {}, fontCss, families, captions: cap = {} }) {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const { W, H, bottom, side } = safeBox(ratio, SAFE_VIDEO);
  const { bg, fg, accent } = brandColors(brand);
  const size = Math.max(48, cap.size || 64);
  const cue = (cap.cues || []).find(c => t >= c.start && t < c.end);
  const font = cap.font ? `"${cap.font}", ${bodyFont(brand)}` : bodyFont(brand);

  let body = null;
  if (cue) {
    const pop = spring({ frame: frame - Math.round(cue.start * fps), fps, config: { damping: 14, stiffness: 220 }, durationInFrames: 8 });
    body = (
      <div style={{ background: rgba(cap.box || bg, cap.box_alpha ?? .6), borderRadius: 18, padding: '14px 22px', textAlign: 'center', transform: `scale(${.92 + .08 * pop})`, maxWidth: '100%' }}>
        {cue.lines.map((line, li) => (
          <div key={li} style={{ whiteSpace: 'nowrap' }}>
            {line.map((w, wi) => {
              const on = t >= w.start && t < (w.next ?? w.end);
              const said = t >= w.start;
              return <React.Fragment key={wi}>
                {wi ? ' ' : ''}
                <span style={{ padding: '0 .1em', margin: '0 -.05em', borderRadius: 10, background: on ? accent : 'transparent', color: on ? onColor(accent) : (cap.color || fg), opacity: said || on ? 1 : .82 }}>{w.w}</span>
              </React.Fragment>;
            })}
          </div>
        ))}
      </div>
    );
  }

  return (
    <AbsoluteFill style={{ backgroundColor: 'transparent' }}>
      <BrandFonts css={fontCss} families={families} />
      <div style={{ position: 'absolute', left: side + 20, right: side + 20, bottom: bottom + 24, display: 'flex', justifyContent: 'center', fontFamily: font, fontWeight: 800, fontSize: size, lineHeight: 1.2, color: cap.color || fg, WebkitFontSmoothing: 'antialiased' }}>
        {body}
      </div>
    </AbsoluteFill>
  );
}
