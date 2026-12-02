// Pop-up labels from cues.json. Each one appears as its phrase is spoken and sits above the head.
// For anything richer than a label (a chart, a counter, a screenshot), write a component of your own,
// time it with C('a spoken phrase') from lib.ts, and add it to Film.tsx.
import React from 'react';
import {CUES, FPS, SAFE_TOP, W, clamp, cue, faceAt, popIn} from './lib';

const HEIGHT = 120;
const LABELS = CUES.filter((c) => c.text).map((c) => {
  const s = cue(c.phrase, c.nth ?? 0);
  return {text: c.text as string, s, e: s + (c.hold ?? 1.6)};
});

export const Callouts: React.FC<{fr: number}> = ({fr}) => {
  const t = fr / FPS;
  const on = LABELS.filter((l) => t >= l.s && t < l.e);
  if (!on.length) return null;
  const l = on[on.length - 1];
  const face = faceAt(Math.round(l.s * FPS));
  const top = face ? clamp(face.y - 90 - HEIGHT, SAFE_TOP, 900) : SAFE_TOP + 40;
  const k = popIn(fr, Math.round(l.s * FPS), 8) * (1 - clamp((t - (l.e - 0.15)) / 0.15));
  return (
    <div style={{position: 'absolute', left: 0, top, width: W, height: HEIGHT, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
      <div
        style={{
          transform: `scale(${k})`, background: 'white', color: 'black', borderRadius: 28, padding: '18px 44px',
          fontFamily: "'Arial Black', 'Helvetica Neue', Arial, sans-serif", fontWeight: 900, fontSize: 64, letterSpacing: -1,
          boxShadow: '0 14px 40px rgba(0,0,0,0.45)', whiteSpace: 'nowrap',
        }}
      >
        {l.text}
      </div>
    </div>
  );
};
