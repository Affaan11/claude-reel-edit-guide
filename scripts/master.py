"""Step 9. Final export: the rendered picture plus the mix, at a set loudness.

    python <skill>/scripts/master.py [--video out/film.raw.mp4] [--mix out/mix.wav] [--out out/final.mp4] [--lufs -14]

Writes a 1080x1920, 30 fps H.264 file with AAC sound. Loudness is measured first, then set in a second pass.
If the render is in full-range colour (Remotion can write that), it is converted to standard-range BT.709.
"""
import argparse, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

ap = argparse.ArgumentParser()
ap.add_argument('--video', default=os.path.join('out', 'film.raw.mp4'))
ap.add_argument('--mix', default=os.path.join('out', 'mix.wav'))
ap.add_argument('--out', default=os.path.join('out', 'final.mp4'))
ap.add_argument('--lufs', type=float, default=-14.0)
ap.add_argument('--peak', type=float, default=-1.5)
args = ap.parse_args()
need('ffmpeg', 'ffprobe')
for f in (args.video, args.mix):
    if not os.path.exists(f):
        die('missing file: %s' % f)

target = 'loudnorm=I=%.1f:TP=%.1f:LRA=11' % (args.lufs, args.peak)
r = run(['ffmpeg', '-hide_banner', '-nostats', '-i', args.mix, '-af', target + ':print_format=json', '-f', 'null', '-'])
m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
af = target + ':measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true' % (
    m['input_i'], m['input_tp'], m['input_lra'], m['input_thresh'], m['target_offset'])

rng = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_range', '-of', 'csv=p=0', args.video]).stdout.strip()
vf = 'scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p' if rng == 'pc' else 'format=yuv420p'

run(['ffmpeg', '-v', 'error', '-y', '-i', args.video, '-i', args.mix, '-map', '0:v:0', '-map', '1:a:0',
     '-vf', vf, '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-maxrate', '10M', '-bufsize', '20M', '-profile:v', 'high', '-r', '30',
     '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart',
     '-af', af, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', args.out])
save(os.path.join('out', 'master.json'), {'file': args.out.replace('\\', '/'), 'lufs': args.lufs, 'peak': args.peak, 'source_range': rng or 'untagged'})
print('%s  (mix measured %s LUFS, set to %.1f; source colour range: %s)' % (args.out, m['input_i'], args.lufs, rng or 'untagged'))
