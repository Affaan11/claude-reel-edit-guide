"""Step 2. Draft a cut list for the chosen take: one piece per stretch of voice, pauses removed.

    python <skill>/scripts/cutlist.py raw/take3.mov [--min-pause 0.15] [--pad 0.04]

Writes edit/cutlist.json: {"src": ..., "pieces": [{"src": [start, end], "text": "..."}]}.
It is a draft. Open it, delete a piece to remove a line, fix a start or end, correct the text.
The text is what the captions will show, so make it match what is said. Then run cut.py.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ap = argparse.ArgumentParser()
ap.add_argument('take')
ap.add_argument('--min-pause', type=float, default=0.15, help='a silence at least this long becomes a cut (seconds)')
ap.add_argument('--pad', type=float, default=0.04, help='air kept before and after each piece (seconds)')
ap.add_argument('--tail', type=float, default=0.2, help='extra air after the very last word (seconds)')
ap.add_argument('--model', default='medium.en')
args = ap.parse_args()
need('ffmpeg', 'ffprobe')

stem = os.path.splitext(os.path.basename(args.take))[0]
wav = os.path.join('edit', 'takes', stem + '.wav')
wj = os.path.join('edit', 'takes', stem + '.words.json')
if not os.path.exists(wav):
    to_wav(args.take, wav)
a, sr = read_wav(wav)
if os.path.exists(wj):
    words = load(wj)
else:
    words = transcribe(a, args.model)
    save(wj, words)
if not words:
    die('no speech found in %s' % args.take)

runs = speech_runs(a, sr, args.min_pause)
if not runs:
    die('no voice found above the room noise in %s' % args.take)
bucket = [[] for _ in runs]
for w in words:
    mid = (w['s'] + w['e']) / 2
    inside = [i for i, (s, e) in enumerate(runs) if s - 0.05 <= mid <= e + 0.05]
    i = inside[0] if inside else min(range(len(runs)), key=lambda k: min(abs(mid - runs[k][0]), abs(mid - runs[k][1])))
    bucket[i].append(w)

total = duration(args.take)
pieces, prev_end = [], 0.0
for (s, e), ws in zip(runs, bucket):
    if not ws:
        print('skipped %.2f-%.2f: sound without words (breath, click or noise)' % (s, e))
        continue
    s2 = max(prev_end, s - args.pad)
    e2 = min(total, e + args.pad)
    pieces.append({'src': [round(s2, 3), round(e2, 3)], 'text': ' '.join(w['w'] for w in ws)})
    prev_end = e2

if pieces:  # a last word fades out below the voice level; keep its tail
    pieces[-1]['src'][1] = round(min(total, pieces[-1]['src'][1] + args.tail), 3)

save(os.path.join('edit', 'cutlist.json'), {'fps': FPS, 'src': args.take.replace('\\', '/'), 'pieces': pieces})
kept = sum(p['src'][1] - p['src'][0] for p in pieces)
for i, p in enumerate(pieces):
    print('%2d  %6.2f-%6.2f  %s' % (i, p['src'][0], p['src'][1], p['text']))
print('\n%d pieces. Take %.1f s -> cut %.1f s. Edit edit/cutlist.json, then run cut.py.' % (len(pieces), total, kept))
