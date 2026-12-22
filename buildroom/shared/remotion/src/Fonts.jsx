import React, { useEffect, useState } from 'react';
import { continueRender, delayRender } from 'remotion';

// render.mjs turns the brand's fonts (local font_files, or the Google Fonts named in display_font and
// body_font) into @font-face rules with the files inlined, so rendering never depends on the network.
// This waits for them before the first frame is captured.
export function BrandFonts({ css, families = [] }) {
  const [handle] = useState(() => delayRender('Loading brand fonts'));
  useEffect(() => {
    const want = families.filter(Boolean);
    Promise.all(want.flatMap(f => ['400', '700'].map(w => document.fonts.load(`${w} 40px "${f}"`))))
      .then(() => document.fonts.ready)
      .catch(() => {})
      .finally(() => continueRender(handle));
  }, [handle]);
  return css ? <style>{css}</style> : null;
}
