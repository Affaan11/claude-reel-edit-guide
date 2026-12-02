---
name: reel-edit
description: Edit phone recordings of a person talking to camera into a finished vertical reel (1080x1920) using only code. Compares takes, cuts pauses, times every word, burns in word captions that stay off the face, adds pop-up labels and sounds on spoken words, exports and tests the file. Use when someone gives raw talking-head takes and wants a reel, short or TikTok edited without opening an editing app.
---

# reel-edit

Turn raw talking-head takes into a finished 9:16 reel with ffmpeg, Whisper and Remotion. No editing app.

The scripts are in `scripts/` next to this file. Below, `SKILL` means this skill's folder. Run every command from the person's project folder.

## The one rule

**Every time in the edit comes from a spoken word.** Captions, labels, graphics and sounds all look up a phrase in `edit/words.json`. Never type a time by hand. If the cut changes, run the steps again and everything moves with it.

## Before you start

Check these and say plainly what is missing. Do not work around a missing tool.

- `ffmpeg` and `ffprobe` on PATH
- Python 3 (tested with 3.12) with the packages in `SKILL/requirements.txt` (`pip install -r SKILL/requirements.txt`, or prefix each Python command with `uv run --with faster-whisper --with "numpy<2" --with "opencv-python-headless==4.9.0.80"`)
- Node.js (tested with 24), for the Remotion render

The first transcription downloads a Whisper model (about 1.5 GB for `medium.en`). Tell the person before it starts. `--model small.en` is smaller and faster and less accurate.

## Project folder

```
my-reel/
  raw/    the takes, as filmed
  edit/   made by the scripts: takes, cutlist.json, presenter.mp4, voice.wav, words.json, faces.json, cues.json
  film/   the Remotion project, copied from SKILL/template
  out/    the render, the mix, the final file
```

## Steps

1. **Compare the takes.** `python SKILL/scripts/takes.py raw/a.mov raw/b.mov raw/c.mov`
   Read the table and the transcripts. The numbers measure pace, pauses and stumbles. They do not measure energy, and you cannot hear. Pull a few frames from each take with ffmpeg and look at them, then pick one and tell the person which and why. If they have a preference, theirs wins.

2. **Draft the cut list.** `python SKILL/scripts/cutlist.py raw/c.mov`
   It writes `edit/cutlist.json`, one piece per stretch of voice, with pauses of 0.15 seconds or more removed.

3. **Edit the cut list by hand.** This is the edit. Open `edit/cutlist.json` and:
   - correct the `text` of each piece so it matches what is said (names, numbers, brand words). The captions show this text.
   - delete a piece to remove a line. To remove part of a piece, look up the word times in `edit/takes/<take>.words.json` and move the piece's start or end.
   - join a stray one-word piece to its neighbour.
   Check the first sentence. If it is slow or starts with a wind-up, say so before going further: the first three seconds decide whether people stay.

4. **Make the cut.** `python SKILL/scripts/cut.py` writes `edit/presenter.mp4` and `edit/voice.wav`.

5. **Time every word.** `python SKILL/scripts/words.py`
   Read every `MISMATCH` line. If the text in the cut list is wrong, fix it there and run `cut.py` and `words.py` again.

6. **Find the face.** `python SKILL/scripts/faces.py`

7. **Write the cues.** `edit/cues.json` is a list. Each cue fires as its phrase is spoken:
   ```json
   [
     {"phrase": "132 million", "text": "132M VIEWS", "sound": "pop"},
     {"phrase": "So I copied", "sound": "whoosh"},
     {"phrase": "comment down below", "text": "COMMENT \"CLAUDE\"", "sound": "tick", "hold": 2.2}
   ]
   ```
   `text` shows a label above the head for `hold` seconds (1.6 by default). `sound` is `pop`, `tick`, `thump` or `whoosh`. Either can be left out. Use `"nth": 1` for the second time a phrase is said. Put a cue on a number, a name or a turn in the story, not on every sentence.

8. **Build the film.** `python SKILL/scripts/film.py`, then in `film/`: `npm install` (first time only) and
   `npx remotion render src/index.ts Film ../out/film.raw.mp4 --codec h264 --crf 16`
   Before the full render, check a few frames: `npx remotion still src/index.ts Film ../out/still.png --frame=150 --scale=0.4`. Look at them. Captions must be readable, inside the picture and off the face.
   Run `film.py` again after any change to the cut, the words or the cues.

9. **Mix the sound.** `python SKILL/scripts/mix.py` or, with music, `python SKILL/scripts/mix.py --music path/to/track.mp3`
   No music comes with this skill. Use only a track the person has the right to use, and ask if you are not sure.

10. **Export.** `python SKILL/scripts/master.py` writes `out/final.mp4`.

11. **Test the file.** `python SKILL/scripts/check.py`
    Show the person the PASS and FAIL lines as they are. A FAIL or a SKIP is reported, never hidden.

12. **Hand it over and take notes.** Give them `out/final.mp4`. When they say what to change, change the cut list or the cues and run the steps again from that point.

## Graphics beyond labels

The template gives captions and labels. For a chart, a counter, a screenshot or a split screen, write a React component in `film/src/`, time it with `C('a spoken phrase')` from `lib.ts`, and add it to `Film.tsx` between the recording and the captions. Keep words inside `SAFE_TOP` to `SAFE_BOTTOM` (230 to 1440 pixels), because the app covers the rest with its own buttons. Use `faceAt(frame)` to stay off the face.

## What to tell the person, always

- You cannot hear. You measured the sound; you did not listen to it. Ask them to listen once before posting.
- Which lines you removed, and anything in the script you could not verify.
- If you show someone else's video or music, it needs their permission or a licence. Keep it short, label it and credit them.
- Never say the edit is done before `check.py` has run on the exported file.

## Things that go wrong

- **`cue "..." is not in words.json`**: the phrase is not spoken as written. Open `edit/words.json` and copy the words exactly.
- **OpenCV has no face finder**: version 5 dropped it. Install the pinned version in `requirements.txt`.
- **Whisper is slow**: it runs on the processor. That is normal. Use `--model small.en` for a draft.
- **A blank or black render on Windows**: add `--gl=angle` to the render command.
- **Two renders at once** slow each other down. Run one at a time.
