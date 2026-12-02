"""Step 4. Time every word of the cut.

    python <skill>/scripts/words.py

Reads edit/voice.wav and edit/cutlist.json, writes edit/words.json: [{w, s, e, piece}] in seconds of the cut.
The text in cutlist.json is the text of record; the transcription only supplies the timing. Every place where
the two disagree is printed, so fix the text in cutlist.json if it is the one that is wrong and run again.
"""
import argparse, difflib, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ap = argparse.ArgumentParser()
ap.add_argument('--model', default='medium.en')
ap.add_argument('--prompt', default=None)
args = ap.parse_args()
need('ffmpeg')

cl = load(os.path.join('edit', 'cutlist.json'))
if 'dur' not in cl:
    die('run cut.py first')
voice = os.path.join('edit', 'voice.wav')
v16 = os.path.join('edit', 'voice16.wav')
to_wav(voice, v16)
a16, _ = read_wav(v16)
heard = transcribe(a16, args.model, args.prompt)
print('HEARD:', ' '.join(x['w'] for x in heard))

spoken = []
for i, p in enumerate(cl['pieces']):
    for j, tok in enumerate(p['text'].split()):
        spoken.append({'w': tok, 'piece': i, 'first': j == 0})

A = [norm(x['w']) for x in heard]
B = [norm(x['w']) for x in spoken]
mismatch = 0
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
    if tag == 'equal':
        for k in range(i2 - i1):
            spoken[j1 + k]['s'], spoken[j1 + k]['e'] = heard[i1 + k]['s'], heard[i1 + k]['e']
        continue
    mismatch += max(i2 - i1, j2 - j1)
    print('MISMATCH heard=%r text=%r' % (' '.join(x['w'] for x in heard[i1:i2]), ' '.join(x['w'] for x in spoken[j1:j2])))
    if i2 > i1 and j2 > j1:  # spread the heard span over the written words
        s, e, n = heard[i1]['s'], heard[i2 - 1]['e'], j2 - j1
        for k in range(n):
            spoken[j1 + k]['s'], spoken[j1 + k]['e'] = s + (e - s) * k / n, s + (e - s) * (k + 1) / n

# a written word the transcription did not hear: give it the gap between its neighbours
for j, x in enumerate(spoken):
    if 's' in x:
        continue
    prev = next((spoken[k] for k in range(j - 1, -1, -1) if 's' in spoken[k]), None)
    nxt = next((y for y in spoken[j + 1:] if 's' in y), None)
    lo = prev['e'] if prev else cl['pieces'][x['piece']]['at']
    hi = nxt['s'] if nxt else cl['dur']
    if prev and hi - lo < 0.12:  # no gap to speak of: share the previous word's time instead
        lo = prev['s'] + 0.5 * (hi - prev['s'])
        prev['e'] = lo
    x['s'], x['e'] = lo, max(lo + 0.06, hi)
    print('FILLED %r between %.2f and %.2f' % (x['w'], lo, hi))

# Whisper places a word that follows a cut a little early: move it to where the voice really starts
a48, sr = read_wav(voice)
db, thr = envelope(a48, sr)
for x in spoken:
    if x['first']:
        i = int(cl['pieces'][x['piece']]['at'] * 100)
        stop = min(len(db), i + 40)
        while i < stop and db[i] < thr:
            i += 1
        if i < stop:
            x['s'] = i / 100

for i, x in enumerate(spoken):  # in order, no overlaps, no zero-length words
    if i + 1 < len(spoken):
        x['e'] = min(x['e'], spoken[i + 1]['s'])
    x['e'] = max(x['e'], x['s'] + 0.06)

out = [{'w': x['w'], 's': round(x['s'], 3), 'e': round(x['e'], 3), 'piece': x['piece']} for x in spoken]
save(os.path.join('edit', 'words.json'), out)
for p in range(len(cl['pieces'])):
    print('%6.2f | %s' % (cl['pieces'][p]['at'], '  '.join('%s@%.2f' % (x['w'], x['s']) for x in out if x['piece'] == p)))
print('\n%d words timed, %d not matched one to one. Wrote edit/words.json.' % (len(out), mismatch))
