"""Step 7. Mix the sound: voice, a sound on every cue, and music if you have some.

    python <skill>/scripts/mix.py [--music path/to/track.mp3] [--music-db -14] [--sfx-db -9]

Reads edit/voice.wav, edit/words.json and edit/cues.json, writes out/mix.wav (48 kHz stereo).
Each cue's sound lands where its phrase is spoken, from the same words.json the picture uses.
The sounds are made here in code: pop, thump, whoosh, tick. Music is never included with this skill;
use a track you have the right to use. --music-db is how far the music sits under the voice.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

SR = 48000


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x)) + 1e-12))


def gain(db):
    return 10 ** (db / 20)


def pop():
    t = np.arange(int(0.11 * SR)) / SR
    f = 900 * np.exp(-t * 9) + 420
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 38)


def tick():
    t = np.arange(int(0.035 * SR)) / SR
    return np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 140)


def thump():
    t = np.arange(int(0.32 * SR)) / SR
    f = 55 + 95 * np.exp(-t * 26)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 13)
    click = np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 320) * 0.25
    return body + click


def whoosh():
    n = int(0.5 * SR)
    t = np.arange(n) / n
    noise = np.random.default_rng(7).standard_normal(n)
    out, y = np.zeros(n), 0.0
    k = 0.02 + 0.5 * np.sin(np.pi * t) ** 2  # the filter opens and closes, so the hiss sweeps up and back
    for i in range(n):
        y += k[i] * (noise[i] - y)
        out[i] = y
    return out * np.sin(np.pi * t) ** 2


SOUNDS = {'pop': pop, 'tick': tick, 'thump': thump, 'whoosh': whoosh}

ap = argparse.ArgumentParser()
ap.add_argument('--music', default=None)
ap.add_argument('--music-db', type=float, default=-14.0, help='music level against the voice, in dB (negative is quieter)')
ap.add_argument('--sfx-db', type=float, default=-9.0, help='sound-effect peak against the voice peak, in dB')
args = ap.parse_args()
need('ffmpeg')

cl = load(os.path.join('edit', 'cutlist.json'))
words = load(os.path.join('edit', 'words.json'))
cues = load(os.path.join('edit', 'cues.json')) if os.path.exists(os.path.join('edit', 'cues.json')) else []
voice, sr = read_wav(os.path.join('edit', 'voice.wav'))
if sr != SR or voice.ndim != 1:
    die('edit/voice.wav should be 48 kHz mono; run cut.py again')
N = int(round(cl['dur'] * SR))
voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
voice = voice * (gain(-3.0) / (np.abs(voice).max() + 1e-9))  # voice peaks at -3 dBFS
db, thr = envelope(voice, SR)
talking = np.repeat(db > thr, SR // 100)
voice_level = rms_db(voice[:len(talking)][talking]) if talking.any() else rms_db(voice)

sfx = np.zeros(N)
sheet = []
for c in cues:
    name = c.get('sound')
    if not name:
        continue
    if name not in SOUNDS:
        die('unknown sound %r in cues.json. Use one of: %s' % (name, ', '.join(SOUNDS)))
    at = words[find_phrase(words, c['phrase'], c.get('nth', 0))]['s']
    s = SOUNDS[name]()
    s = s / (np.abs(s).max() + 1e-9) * gain(-3.0 + args.sfx_db)
    i = max(0, int(at * SR) - (int(0.2 * SR) if name == 'whoosh' else 0))  # a whoosh peaks on the word
    j = min(N, i + len(s))
    sfx[i:j] += s[:j - i]
    sheet.append('%7.2f s  %-7s on "%s"' % (at, name, c['phrase']))

music = np.zeros((N, 2))
if args.music:
    if not os.path.exists(args.music):
        die('no such music file: %s' % args.music)
    tmp = os.path.join('out', 'music48.wav')
    to_wav(args.music, tmp, SR, channels=2)
    m, _ = read_wav(tmp)
    if m.ndim == 1:
        m = np.stack([m, m], 1)
    m = np.tile(m, (N // len(m) + 1, 1))[:N]
    m = m * gain(voice_level + args.music_db - rms_db(m))
    fi, fo = int(0.3 * SR), int(1.0 * SR)
    m[:fi] *= np.linspace(0, 1, fi)[:, None]
    m[-fo:] *= np.linspace(1, 0, fo)[:, None]
    music = m

mix = np.stack([voice + sfx, voice + sfx], 1) + music
peak = np.abs(mix).max()
if peak > 0.98:
    mix = mix * (0.98 / peak)
write_wav(os.path.join('out', 'mix.wav'), mix, SR)
with open(os.path.join('out', 'cue-sheet.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(sheet) + '\n')
print('\n'.join(sheet) if sheet else 'no sounds in cues.json')
print('voice %.1f dB while talking; music %s; %d sounds. Wrote out/mix.wav.' % (
    voice_level, ('%.0f dB under the voice' % -args.music_db) if args.music else 'none', len(sheet)))
