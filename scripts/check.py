"""Step 10. Test the exported file itself. Prints PASS or FAIL per test and exits 1 if any test fails.

    python <skill>/scripts/check.py [out/final.mp4] [--no-speech]

--no-speech skips the test that transcribes the export (it needs faster-whisper). A skipped test is printed
as SKIP and is not a pass: say so when you report the result.
"""
import argparse, difflib, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ap = argparse.ArgumentParser()
ap.add_argument('file', nargs='?', default=os.path.join('out', 'final.mp4'))
ap.add_argument('--no-speech', action='store_true')
ap.add_argument('--model', default='medium.en')
args = ap.parse_args()
need('ffmpeg', 'ffprobe')
F = args.file
if not os.path.exists(F):
    die('missing file: %s' % F)

results = []
def test(name, ok, detail):
    results.append(ok)
    print('%s  %s: %s' % ('PASS' if ok else ('SKIP' if ok is None else 'FAIL'), name, detail))

def ff(*a):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *a], capture_output=True, text=True, encoding='utf-8', errors='replace')

cl = load(os.path.join('edit', 'cutlist.json'))
words = load(os.path.join('edit', 'words.json'))
cues = load(os.path.join('edit', 'cues.json')) if os.path.exists(os.path.join('edit', 'cues.json')) else []
target = load(os.path.join('out', 'master.json')) if os.path.exists(os.path.join('out', 'master.json')) else {'lufs': -14.0}

p = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', F]).stdout)
v = next(s for s in p['streams'] if s['codec_type'] == 'video')
a = next((s for s in p['streams'] if s['codec_type'] == 'audio'), None)
dur = float(p['format']['duration'])
test('format', v['codec_name'] == 'h264' and (v['width'], v['height']) == (1080, 1920) and v['r_frame_rate'] == '30/1'
     and v['pix_fmt'] == 'yuv420p' and a is not None and a['codec_name'] == 'aac' and a['sample_rate'] == '48000',
     '%s %dx%d %s %s %s, %s' % (v['codec_name'], v['width'], v['height'], v['r_frame_rate'], v['pix_fmt'], v.get('color_range', 'range untagged'),
                                 ('%s %s Hz' % (a['codec_name'], a['sample_rate'])) if a else 'NO SOUND'))
test('duration', abs(dur - cl['dur']) <= 0.07, '%.2f s (cut list %.2f s)' % (dur, cl['dur']))

if a is None:
    test('loudness', False, 'the file has no sound')
else:
    r = ff('-i', F, '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
    tail = r[r.rfind('Summary:'):]
    I = float(re.search(r'I:\s+(-?[\d.]+) LUFS', tail).group(1))
    TP = float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail).group(1))
    test('loudness', abs(I - target['lufs']) <= 1.0 and TP <= -1.0, '%.1f LUFS, true peak %.1f dBTP (target %.1f LUFS, peak under -1)' % (I, TP, target['lufs']))

n = int(run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', F]).stdout.strip().split(',')[0])
want = round(cl['dur'] * FPS)
test('frames decode', abs(n - want) <= 1, '%d frames decoded, %d expected' % (n, want))

y = [float(x) for x in re.findall(r'YAVG=([\d.]+)', ff('-i', F, '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-an', '-f', 'null', '-').stdout)]
dark = sum(x < 4 for x in y)
test('no black frames', bool(y) and dark == 0, '%d of %d frames darker than 4/255 (darkest %.1f)' % (dark, len(y), min(y) if y else -1))
jumps = sum(1 for i in range(1, len(y) - 1) if abs(y[i] - y[i - 1]) > 22 and abs(y[i] - y[i + 1]) > 22 and (y[i] - y[i - 1]) * (y[i] - y[i + 1]) > 0)
test('no one-frame flashes', jumps == 0, '%d single frames whose brightness jumps both ways by more than 22/255' % jumps)
fz = re.findall(r'freeze_duration: ([\d.]+)', ff('-i', F, '-vf', 'freezedetect=n=0.001:d=0.5', '-an', '-f', 'null', '-').stderr)
test('no frozen picture', not fz, 'longest freeze %.2f s' % max([float(x) for x in fz] + [0.0]))

ordered = all(words[i]['s'] < words[i]['e'] and (i == 0 or words[i]['s'] >= words[i - 1]['s']) for i in range(len(words)))
want_words = sum(len(pc['text'].split()) for pc in cl['pieces'])
test('every word has a caption time', ordered and len(words) == want_words and words[-1]['e'] <= cl['dur'] + 0.3,
     '%d words timed, %d in the cut list, last ends at %.2f s' % (len(words), want_words, words[-1]['e'] if words else 0))

missing = []
for c in cues:
    q = [norm(x) for x in c['phrase'].split()]
    hits = [i for i in range(len(words) - len(q) + 1) if all(norm(words[i + j]['w']) == q[j] for j in range(len(q)))]
    if c.get('nth', 0) >= len(hits):
        missing.append(c['phrase'])
test('every cue is spoken', not missing, '%d cues; missing: %s' % (len(cues), missing or 'none'))

if a is None:
    test('speech matches the cut', False, 'the file has no sound')
elif args.no_speech:
    test('speech matches the cut', None, 'skipped with --no-speech')
else:
    wav = os.path.join('out', 'check16.wav')
    to_wav(F, wav)
    a16, _ = read_wav(wav)
    heard = [norm(x['w']) for x in transcribe(a16, args.model)]
    text = [norm(t) for pc in cl['pieces'] for t in pc['text'].split()]
    heard, text = [h for h in heard if h], [t for t in text if t]
    ratio = difflib.SequenceMatcher(None, heard, text, autojunk=False).ratio()
    test('speech matches the cut', ratio >= 0.9, '%.1f%% word match over %d words' % (ratio * 100, len(text)))

fails = sum(r is False for r in results)
skips = sum(r is None for r in results)
print('\n%d of %d tests passed%s' % (sum(r is True for r in results), len(results), (', %d skipped' % skips) if skips else ''))
sys.exit(1 if fails else 0)
