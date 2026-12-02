"""Step 1. Compare takes of the same script.

    python <skill>/scripts/takes.py raw/take1.mov raw/take2.mov raw/take3.mov

Writes edit/takes/<name>.wav, edit/takes/<name>.words.json and edit/takes/summary.json, and prints a table.
The numbers measure delivery (pace, pauses, stumbles). They do not measure energy or how a take looks:
look at frames of each take, or ask the person, before choosing.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

FILLERS = {'um', 'uh', 'er', 'erm', 'uhm', 'hmm'}

ap = argparse.ArgumentParser()
ap.add_argument('takes', nargs='+')
ap.add_argument('--model', default='medium.en', help='faster-whisper model (medium.en is slow but accurate; small.en is faster)')
ap.add_argument('--prompt', default=None, help='names and unusual words in the script, to help the transcription')
args = ap.parse_args()
need('ffmpeg', 'ffprobe')

rows = []
for f in args.takes:
    if not os.path.exists(f):
        die('no such file: %s' % f)
    stem = os.path.splitext(os.path.basename(f))[0]
    wav = os.path.join('edit', 'takes', stem + '.wav')
    to_wav(f, wav)
    a, sr = read_wav(wav)
    words = transcribe(a, args.model, args.prompt)
    save(os.path.join('edit', 'takes', stem + '.words.json'), words)
    if not words:
        print('%s: no speech found' % f)
        continue
    gaps = [words[i + 1]['s'] - words[i]['e'] for i in range(len(words) - 1)]
    spoken = words[-1]['e'] - words[0]['s']
    keys = [norm(w['w']) for w in words]
    rows.append({
        'take': f.replace('\\', '/'),
        'seconds': round(duration(f), 1),
        'words': len(words),
        'words_per_second': round(len(words) / spoken, 2),
        'first_word_at': words[0]['s'],
        'pauses_over_half_second': sum(g > 0.5 for g in gaps),
        'longest_pause': round(max(gaps), 2) if gaps else 0,
        'fillers': sum(k in FILLERS for k in keys),
        'repeated_words': sum(keys[i] == keys[i + 1] and keys[i] != '' for i in range(len(keys) - 1)),
        'unsure_words': sum(w['p'] < 0.5 for w in words),
        'text': ' '.join(w['w'] for w in words),
    })
save(os.path.join('edit', 'takes', 'summary.json'), rows)

cols = ['seconds', 'words', 'words_per_second', 'first_word_at', 'pauses_over_half_second', 'longest_pause', 'fillers', 'repeated_words', 'unsure_words']
print('%-28s' % 'take' + ''.join('%-9s' % c.replace('_', ' ')[:8] for c in cols))
for r in rows:
    print('%-28s' % r['take'][-27:] + ''.join('%-9s' % r[c] for c in cols))
print()
for r in rows:
    print('%s\n  %s\n' % (r['take'], r['text']))
print('Fewer long pauses, fillers, repeats and unsure words is better. Pace near the others is fine.')
print('These numbers do not hear energy. Check frames of each take or ask the person before choosing.')
