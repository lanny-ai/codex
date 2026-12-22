import { useLayoutEffect, useRef, useState } from 'react';
import { cancelRender, continueRender, delayRender } from 'remotion';

// Shrink a text block's font size from max toward min until everything inside its safe box fits:
// no word wider than its line, nothing above the top or below the bottom of the box. If it still
// does not fit at min, the render fails with a clear message instead of shipping clipped text, the
// same rule render_static.mjs applies to still cards.
// The safe box is the nearest ancestor with data-safe; the containers in between must be positioned.
// Children are measured with offsetTop/offsetHeight, which ignore the animation transforms, so the result is the same on every frame.
export function useFit(max, min, label, deps = []) {
  const ref = useRef(null);
  const [size, setSize] = useState(max);
  const [handle] = useState(() => delayRender('Fitting ' + label));
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) { continueRender(handle); return; }
    const box = el.closest('[data-safe]') || el.parentElement;
    // every container from the text up to the safe box (each one positioned, so it is its
    // children's offsetParent) must hold its children
    const boxes = [];
    for (let n = el.parentElement; n; n = n.parentElement) { boxes.push(n); if (n === box) break; }
    const spills = c => {
      const kids = [...c.children];
      if (!kids.length) return false;
      const top = Math.min(...kids.map(k => k.offsetTop));
      const bottom = Math.max(...kids.map(k => k.offsetTop + k.offsetHeight));
      return top < -1 || bottom > c.clientHeight + 1;
    };
    const over = () => el.scrollWidth > el.clientWidth + 1 || boxes.some(spills);
    document.fonts.ready.then(() => {
      let s = max;
      el.style.fontSize = s + 'px';
      while (over() && s > min) { s -= 2; el.style.fontSize = s + 'px'; }
      if (over()) {
        cancelRender(new Error(`"${label}" does not fit inside the safe zone even at ${min}px. Shorten the copy.`));
        return;
      }
      setSize(s);
      continueRender(handle);
    });
  }, deps);
  return [ref, size];
}
