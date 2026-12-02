// Word captions: up to three words at a time, the word being spoken in yellow, never on the face.
import React from 'react';
import {FPS, SAFE_BOTTOM, SAFE_TOP, W, WORDS, Word, clamp, faceAt, popIn} from './lib';

const MAX_WORDS = 3;
const MAX_CHARS = 18;
const SIZE = 84;
export const BOX = 110; // height of the caption line, in pixels

type Cap = {words: Word[]; s: number; e: number; y: number};

const build = (): Cap[] => {
  const caps: Cap[] = [];
  WORDS.forEach((w, i) => {
    const last = caps[caps.length - 1];
    const prev = WORDS[i - 1];
    const fresh =
      !last ||
      last.words.length >= MAX_WORDS ||
      prev.piece !== w.piece ||
      w.s - prev.e > 0.3 ||
      /[.!?,;:]$/.test(prev.w) ||
      last.words.map((x) => x.w).join(' ').length + 1 + w.w.length > MAX_CHARS;
    if (fresh) caps.push({words: [w], s: w.s, e: w.e, y: 0});
    else {
      last.words.push(w);
      last.e = w.e;
    }
  });
  caps.forEach((c, i) => {
    const next = caps[i + 1];
    c.e = next ? Math.min(next.s, c.e + 0.6) : c.e + 0.3; // stay up until the next caption, but not through a long pause
    // lowest the chin gets while this caption is up
    let chin = -1;
    let top = H_NONE;
    for (let f = Math.floor(c.s * FPS); f <= Math.ceil(c.e * FPS); f++) {
      const face = faceAt(f);
      if (face) {
        chin = Math.max(chin, face.y + face.h);
        top = Math.min(top, face.y);
      }
    }
    if (chin < 0) c.y = 1180; // no face found: a fixed height in the lower third
    else if (chin + 70 + BOX <= SAFE_BOTTOM) c.y = clamp(chin + 70, SAFE_TOP, SAFE_BOTTOM - BOX);
    else c.y = clamp(top - 70 - BOX, SAFE_TOP, SAFE_BOTTOM - BOX); // face too low: go above it
  });
  return caps;
};
const H_NONE = 99999;
export const CAPTIONS = build();

export const Captions: React.FC<{fr: number}> = ({fr}) => {
  const t = fr / FPS;
  const cap = CAPTIONS.find((c) => t >= c.s && t < c.e);
  if (!cap) return null;
  const k = 0.86 + 0.14 * popIn(fr, Math.round(cap.s * FPS), 5);
  return (
    <div
      style={{
        position: 'absolute', left: 0, top: cap.y, width: W, height: BOX, display: 'flex', justifyContent: 'center', alignItems: 'center',
        transform: `scale(${k})`, fontFamily: "'Arial Black', 'Helvetica Neue', Arial, sans-serif", fontWeight: 900, fontSize: SIZE,
        textTransform: 'uppercase', letterSpacing: -1, whiteSpace: 'nowrap',
      }}
    >
      {cap.words.map((w, i) => (
        <span
          key={i}
          style={{
            margin: '0 11px', color: t >= w.s ? (t < w.e || i === cap.words.length - 1 || t < cap.words[i + 1].s ? '#FFE14D' : 'white') : 'white',
            WebkitTextStroke: '12px black', paintOrder: 'stroke fill', textShadow: '0 6px 18px rgba(0,0,0,0.55)',
          }}
        >
          {w.w.replace(/[.,;:]+$/, '')}
        </span>
      ))}
    </div>
  );
};
