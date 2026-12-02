"""Step 5. Find the face in the cut, ten times a second.

    python <skill>/scripts/faces.py

Reads edit/presenter.mp4, writes edit/faces.json: [{f, box}] where f is a frame of the cut and box is
[x, y, width, height] in the 1080x1920 picture (null where no face was found yet).
The film uses it to keep captions and labels off the face.
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

try:
    import cv2
except ImportError:
    die('opencv is not installed. Run: pip install opencv-python-headless')

if not hasattr(cv2, 'CascadeClassifier'):
    die('this OpenCV (%s) has no face finder. Install the pinned one: pip install "opencv-python-headless==4.9.0.80" "numpy<2"' % cv2.__version__)

need('ffmpeg')
W, H = 540, 960
src = os.path.join('edit', 'presenter.mp4')
if not os.path.exists(src):
    die('run cut.py first')
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vf', 'fps=10,scale=%d:%d' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                     capture_output=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
finder = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
out, last, missed = [], None, 0
for i, g in enumerate(frames):
    found = finder.detectMultiScale(g, 1.1, 5, minSize=(110, 110))
    if len(found):
        x, y, w, h = max(found, key=lambda b: b[2] * b[3])
        last = [int(x * 2), int(y * 2), int(w * 2), int(h * 2)]
    else:
        missed += 1
    out.append({'f': i * 3, 'box': last})
save(os.path.join('edit', 'faces.json'), out)
boxes = np.array([o['box'] for o in out if o['box']])
print('%d samples, %d without a face (they reuse the last one found)' % (len(out), missed))
if len(boxes):
    print('face top %d to %d, chin %d to %d, centre x %d to %d (picture is 1080 x 1920)' % (
        boxes[:, 1].min(), boxes[:, 1].max(), (boxes[:, 1] + boxes[:, 3]).min(), (boxes[:, 1] + boxes[:, 3]).max(),
        (boxes[:, 0] + boxes[:, 2] / 2).min(), (boxes[:, 0] + boxes[:, 2] / 2).max()))
else:
    print('No face found at all. Captions will sit at a fixed height. Check edit/presenter.mp4.')
