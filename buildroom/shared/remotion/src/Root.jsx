import React from 'react';
import { Composition } from 'remotion';
import { EndCard, INTRO } from './EndCard.jsx';
import { LowerThird } from './LowerThird.jsx';
import { Captions } from './Captions.jsx';
import { RATIOS } from './shared.js';

// Every composition reads the same props: {ratio, fps, brand, fontCss, families, end_card,
// lower_third, captions}. render.mjs builds them from the props JSON. Size and length come from the
// props, so one composition serves every ratio.
const preview = {
  ratio: '9x16', fps: 30, fontCss: '', families: [],
  brand: { name: 'Harbor Lane Bookkeeping', display_font: 'Georgia', body_font: 'Arial', bg: '#0e2a3b', fg: '#f6f1e7', accent: '#f0a93b', muted: '#9fb6c3' },
  end_card: { hook: 'Get your books *caught up* before tax season', url: 'harborlanebooks.example', cta: 'Book a free 20-minute call', dur: 4 },
  lower_third: { name: 'Alex Sample', title: 'Owner, Harbor Lane Bookkeeping', dur: 5 },
  captions: { cues: [{ start: 0, end: 2, lines: [[{ w: 'Preview', start: 0, end: 1 }, { w: 'captions', start: 1, end: 2 }]] }], end: 2 },
};

const size = (props, seconds) => {
  const [width, height] = RATIOS[props.ratio] || RATIOS['9x16'];
  const fps = props.fps || 30;
  return { width, height, fps, durationInFrames: Math.max(1, Math.round(seconds * fps)) };
};

export const Root = () => (
  <>
    <Composition id="EndCard" component={EndCard} defaultProps={preview} width={1080} height={1920} fps={30} durationInFrames={120}
      calculateMetadata={({ props }) => size(props, Math.max(INTRO + 2.5, props.end_card?.dur ?? 4))} />
    <Composition id="LowerThird" component={LowerThird} defaultProps={preview} width={1080} height={1920} fps={30} durationInFrames={150}
      calculateMetadata={({ props }) => size(props, Math.max(2, props.lower_third?.dur ?? 5))} />
    <Composition id="Captions" component={Captions} defaultProps={preview} width={1080} height={1920} fps={30} durationInFrames={60}
      calculateMetadata={({ props }) => size(props, props.captions?.end ?? 2)} />
  </>
);
