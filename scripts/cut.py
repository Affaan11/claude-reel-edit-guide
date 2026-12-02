"""Step 3. Make the cut from edit/cutlist.json.

    python <skill>/scripts/cut.py

Writes edit/presenter.mp4 (1080x1920, 30 fps, no sound) and edit/voice.wav (48 kHz mono), and adds
"at" (where each piece starts in the cut) and "dur" (the length of the cut) to edit/cutlist.json.
Every start and end is moved to the nearest frame, so picture and sound stay the same length.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

need('ffmpeg', 'ffprobe')
cl = load(os.path.join('edit', 'cutlist.json'))
src = cl['src']
if not os.path.exists(src):
    die('the take in cutlist.json does not exist: %s' % src)
pieces = [p for p in cl['pieces'] if not p.get('drop')]
if not pieces:
    die('cutlist.json has no pieces')

t, out = 0, []
for p in pieces:
    a, b = round(p['src'][0] * FPS), round(p['src'][1] * FPS)
    if b <= a:
        die('piece %r is empty' % p['text'])
    out.append({'src': [round(a / FPS, 4), round(b / FPS, 4)], 'at': round(t / FPS, 4), 'text': p['text'], '_f': (a, b)})
    t += b - a
n = len(out)

v = '[0:v]fps=%d,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,split=%d%s;' % (FPS, n, ''.join('[x%d]' % i for i in range(n)))
a = '[0:a]aresample=48000,asplit=%d%s;' % (n, ''.join('[y%d]' % i for i in range(n)))
for i, p in enumerate(out):
    f0, f1 = p['_f']
    d = (f1 - f0) / FPS
    v += '[x%d]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS[v%d];' % (i, f0, f1, i)
    a += '[y%d]atrim=start=%.5f:end=%.5f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.5f:d=0.02[a%d];' % (i, f0 / FPS, f1 / FPS, max(0, d - 0.02), i)
fc = (v + a + ''.join('[v%d]' % i for i in range(n)) + 'concat=n=%d:v=1:a=0,format=yuv420p[v];' % n
      + ''.join('[a%d]' % i for i in range(n)) + 'concat=n=%d:v=0:a=1[a]' % n)

run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-filter_complex', fc,
     '-map', '[v]', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-g', '15', '-an', os.path.join('edit', 'presenter.mp4'),
     '-map', '[a]', '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', os.path.join('edit', 'voice.wav')])

for p in out:
    del p['_f']
save(os.path.join('edit', 'cutlist.json'), {'fps': FPS, 'src': src, 'pieces': out, 'dur': round(t / FPS, 4)})
print('%d pieces, %.2f s. Wrote edit/presenter.mp4 and edit/voice.wav.' % (n, t / FPS))
