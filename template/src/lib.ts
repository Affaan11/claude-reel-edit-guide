// The data of the cut, and the one rule of this film: every time comes from a spoken word.
// words.json, cutlist.json, faces.json and cues.json are copied in by scripts/film.py. Do not edit them here.
import wordsJson from './words.json';
import cutlistJson from './cutlist.json';
import facesJson from './faces.json';
import cuesJson from './cues.json';

export const FPS = 30;
export const W = 1080;
export const H = 1920;
// Instagram covers the top and bottom of a reel with its own buttons and text. Keep words inside this band.
export const SAFE_TOP = 230;
export const SAFE_BOTTOM = 1440;

export type Word = {w: string; s: number; e: number; piece: number};
export type Piece = {src: [number, number]; at: number; text: string};
export type Box = {x: number; y: number; w: number; h: number};
export type Cue = {phrase: string; nth?: number; text?: string; sound?: string; hold?: number};

export const WORDS = wordsJson as unknown as Word[];
const cut = cutlistJson as unknown as {dur: number; pieces: Piece[]};
export const PIECES = cut.pieces;
export const DUR = cut.dur;
export const TOTAL = Math.round(DUR * FPS);
export const CUES = cuesJson as unknown as Cue[];
const FACES = facesJson as unknown as {f: number; box: [number, number, number, number] | null}[];

const plain = (s: string) => s.toLowerCase().replace(/[^a-z0-9']/g, '');

/** Start of a spoken phrase, in seconds. Throws, naming the phrase, if it is not said. */
export const cue = (phrase: string, nth = 0): number => {
  const want = phrase.split(/\s+/).map(plain);
  let seen = 0;
  for (let i = 0; i + want.length <= WORDS.length; i++) {
    if (want.every((x, j) => plain(WORDS[i + j].w) === x)) {
      if (seen === nth) return WORDS[i].s;
      seen++;
    }
  }
  throw new Error(`cue "${phrase}" (occurrence ${nth + 1}) is not in words.json`);
};
/** The same, in frames. */
export const C = (phrase: string, nth = 0): number => Math.round(cue(phrase, nth) * FPS);

/** Which piece of the cut list a frame belongs to. */
export const pieceAt = (fr: number): number => {
  const t = fr / FPS;
  let k = 0;
  PIECES.forEach((p, i) => {
    if (t >= p.at - 1e-6) k = i;
  });
  return k;
};

// Every second piece is shown slightly closer, so a cut reads as a change of shot and not as a glitch.
export const PUNCH = 1.07;
export const punchAt = (fr: number): number => (pieceAt(fr) % 2 === 1 ? PUNCH : 1);

const rawFace = (fr: number): Box | null => {
  if (!FACES.length) return null;
  const i = Math.min(FACES.length - 1, Math.max(0, Math.round(fr / 3)));
  const hit = FACES[i].box ?? FACES.find((f) => f.box)?.box ?? null;
  return hit ? {x: hit[0], y: hit[1], w: hit[2], h: hit[3]} : null;
};
/** The point the punch-in grows from: the face at the start of the piece, so it does not drift mid-shot. */
export const originAt = (fr: number): {x: number; y: number} => {
  const f = rawFace(Math.round(PIECES[pieceAt(fr)].at * FPS));
  return f ? {x: f.x + f.w / 2, y: f.y + f.h / 2} : {x: W / 2, y: 760};
};
/** Where the face is on screen at a frame, after the punch-in. Null if no face was found. */
export const faceAt = (fr: number): Box | null => {
  const f = rawFace(fr);
  if (!f) return null;
  const k = punchAt(fr);
  const o = originAt(fr);
  return {x: o.x + (f.x - o.x) * k, y: o.y + (f.y - o.y) * k, w: f.w * k, h: f.h * k};
};

export const clamp = (x: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
/** 0 before `at`, 1 after `at + frames`, eased out in between. */
export const ease = (fr: number, at: number, frames: number) => 1 - Math.pow(1 - clamp((fr - at) / frames), 3);
/** The same with a small overshoot, for things that pop in. */
export const popIn = (fr: number, at: number, frames = 8) => {
  const t = clamp((fr - at) / frames);
  return fr < at ? 0 : 1 + 2.4 * Math.pow(t - 1, 3) + 1.4 * Math.pow(t - 1, 2);
};
