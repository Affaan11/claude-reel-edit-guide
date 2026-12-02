# reel-edit: Claude Code edits your reel

A Claude Code skill. You film yourself talking on your phone. Claude Code picks the take, cuts the pauses, adds captions, labels and sounds, and exports a finished vertical reel. You never open an editing app.

By Affaan (@affaan._.ansari on Instagram). It packs the steps Claude Code uses on my reels into one skill.

## Install

Paste this into Claude Code:

```
Install this skill: https://github.com/Affaan11/claude-reel-edit-guide
Clone it into my Claude skills folder as "reel-edit", then check I have ffmpeg, Python and Node.js and tell me what is missing.
```

Or do it yourself:

```
git clone https://github.com/Affaan11/claude-reel-edit-guide ~/.claude/skills/reel-edit
```

## Use

1. Make a folder for the video and put your takes in a folder called `raw` inside it.
2. Open Claude Code in that folder and say:

```
Use the reel-edit skill. My takes are in raw/. Pick the best one, cut the pauses, add captions and export the reel.
```

3. Watch `out/final.mp4` and type what to change.

## Read this first

- **It has been run on one Windows PC, on my own footage. It has not been tried on any other computer.** Treat the first run as a test.
- It is not one prompt. Claude works, you watch the cut, you say what to change.
- Not all of it is free. Claude Code needs a paid Claude plan or API credit. The tools below are free.
- Claude cannot hear. It measures the sound. Listen to the export once yourself before you post.

## What you need

- **Claude Code**
- **ffmpeg**, **Python 3** and **Node.js** (tested with Python 3.12 and Node.js 24)
- Python packages: `faster-whisper`, `numpy`, `opencv-python-headless` (versions pinned in `requirements.txt`)
- About 1.5 GB of disk for the speech-to-text model, downloaded on the first run
- Remotion, which the skill installs with `npm install`. Remotion has its own licence: read it at [remotion.dev](https://www.remotion.dev) before you use it for a company.

## What it does, step by step

| Step | What happens | Script |
|---|---|---|
| 1 | Turns each take into text and compares pace, pauses and stumbles | `takes.py` |
| 2 | Finds every pause of 0.15 seconds or more and drafts a cut list | `cutlist.py` |
| 3 | Claude fixes the text, removes weak lines and checks the first sentence | by hand |
| 4 | Joins the pieces, with short fades so no cut clicks | `cut.py` |
| 5 | Gives every word a start and an end time | `words.py` |
| 6 | Finds your face ten times a second | `faces.py` |
| 7 | Builds the reel in code: your video, a small punch-in on every second cut, word captions under your chin, labels above your head | `film.py` and Remotion |
| 8 | Mixes your voice with sounds made in code, and your music if you give it some | `mix.py` |
| 9 | Exports 1080 by 1920, 30 frames a second, at a set loudness | `master.py` |
| 10 | Runs 10 checks on the exported file | `check.py` |

One rule holds it together: **every time comes from a spoken word.** A label or a sound is written as "when I say `132 million`", never as "at 5.5 seconds". Change the cut and everything moves with it.

```json
[
  {"phrase": "132 million", "text": "132M VIEWS", "sound": "pop"},
  {"phrase": "comment down below", "text": "COMMENT \"CLAUDE\"", "sound": "tick"}
]
```

## What the test run looked like

I ran the whole skill on the three takes of one of my reels (33 to 36 seconds each). It cut the third take from 33.2 to 29.0 seconds, timed 98 words, and the export passed all 10 checks:

```
PASS  format: h264 1080x1920 30/1 yuv420p tv, aac 48000 Hz
PASS  duration: 29.00 s (cut list 29.00 s)
PASS  loudness: -14.0 LUFS, true peak -1.5 dBTP (target -14.0 LUFS, peak under -1)
PASS  frames decode: 870 frames decoded, 870 expected
PASS  no black frames: 0 of 870 frames darker than 4/255 (darkest 120.5)
PASS  no one-frame flashes: 0 single frames whose brightness jumps both ways by more than 22/255
PASS  no frozen picture: longest freeze 0.00 s
PASS  every word has a caption time: 98 words timed, 98 in the cut list, last ends at 28.70 s
PASS  every cue is spoken: 4 cues; missing: none
PASS  speech matches the cut: 96.4% word match over 98 words
```

## What it does not do

- It does not write your script or make a weak first sentence strong. On my own numbers, the first sentence mattered more than the graphics.
- It gives you captions, labels and sounds. Charts, counters and split screens are extra: Claude writes them in the same project for each video. The reel I posted had graphics like that, built for that one video.
- It includes no music and no recorded sound effects. The four sounds are made in code. Bring music you have the right to use.
- If you show someone else's video, keep it short, mute it, label it and credit them.

## Credits

Built with Claude Code. It runs on ffmpeg, faster-whisper, OpenCV and Remotion, each under its own licence. The code in this repo is under the MIT licence.
