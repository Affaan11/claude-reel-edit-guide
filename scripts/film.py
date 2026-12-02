"""Step 6. Set up (or refresh) the film folder.

    python <skill>/scripts/film.py

The first run copies the Remotion template to film/. Every run copies the latest cut into it:
edit/words.json, cutlist.json, faces.json and cues.json -> film/src/, edit/presenter.mp4 -> film/public/.
Run it again after any change to the cut, the words or the cues.
"""
import os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not os.path.isdir('film'):
    shutil.copytree(os.path.join(skill, 'template'), 'film', ignore=shutil.ignore_patterns('node_modules'))
    print('copied the template to film/')
cues = os.path.join('edit', 'cues.json')
if not os.path.exists(cues):
    save(cues, [])
    print('made an empty edit/cues.json')
faces = os.path.join('edit', 'faces.json')
if not os.path.exists(faces):
    save(faces, [])
    print('no edit/faces.json yet: captions will sit at a fixed height until faces.py has run')
words = load(os.path.join('edit', 'words.json'))
for c in load(cues):
    find_phrase(words, c['phrase'], c.get('nth', 0))  # stops here, with the phrase named, if a cue is not spoken
os.makedirs(os.path.join('film', 'public'), exist_ok=True)
for name in ('words.json', 'cutlist.json', 'faces.json', 'cues.json'):
    shutil.copyfile(os.path.join('edit', name), os.path.join('film', 'src', name))
shutil.copyfile(os.path.join('edit', 'presenter.mp4'), os.path.join('film', 'public', 'presenter.mp4'))
print('film/ is up to date. In film/: npm install (first time), then')
print('  npx remotion render src/index.ts Film ../out/film.raw.mp4 --codec h264 --crf 16')
