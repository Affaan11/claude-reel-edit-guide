"""Shared helpers for the reel-edit scripts. Run every script from the project folder (the one that holds raw/)."""
import json, os, re, subprocess, sys, wave
from shutil import which

import numpy as np

FPS = 30


def die(msg):
    sys.exit('reel-edit: ' + msg)


def need(*tools):
    for t in tools:
        if which(t) is None:
            die('%s is not installed or not on PATH' % t)


def run(args, ok_codes=(0,)):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode not in ok_codes:
        die('command failed: %s ...\n%s' % (' '.join(str(a) for a in args[:5]), (r.stderr or '')[-1500:]))
    return r


def load(path):
    if not os.path.exists(path):
        die('missing file: %s' % path)
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, obj):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)


def duration(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).stdout.strip())


def to_wav(src, dst, sr=16000, channels=1):
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', channels, '-ar', sr, '-c:a', 'pcm_s16le', dst])


def read_wav(path):
    """16-bit wav -> (float32 array, sample rate). Mono is (n,), stereo is (n, 2)."""
    with wave.open(path, 'rb') as w:
        sr, ch = w.getframerate(), w.getnchannels()
        if w.getsampwidth() != 2:
            die('%s is not a 16-bit wav' % path)
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return (a.reshape(-1, ch) if ch > 1 else a), sr


def write_wav(path, x, sr=48000):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    x = np.clip(np.asarray(x, dtype=np.float32), -1.0, 1.0)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1 if x.ndim == 1 else x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767.0).astype(np.int16).tobytes())


def envelope(a, sr):
    """Loudness of a mono signal 100 times a second, in dB, and the level that separates voice from room."""
    hop = sr // 100
    n = len(a) // hop
    db = 20 * np.log10(np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))
    db = np.convolve(db, np.ones(3) / 3, 'same')
    lo, hi = np.percentile(db, 5), np.percentile(db, 95)
    return db, lo + 0.33 * (hi - lo)


def speech_runs(a, sr, min_pause=0.15, min_len=0.06):
    """Stretches of voice, in seconds. Silences shorter than min_pause do not split a stretch."""
    db, thr = envelope(a, sr)
    on = db > thr
    runs, i, n = [], 0, len(on)
    while i < n:
        j = i
        while j < n and on[j] == on[i]:
            j += 1
        if on[i]:
            runs.append([i / 100, j / 100])
        i = j
    merged = []
    for s, e in runs:
        if merged and s - merged[-1][1] < min_pause:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged if e - s >= min_len]


def transcribe(a16, model='medium.en', prompt=None):
    """16 kHz mono float array -> [{w, s, e, p}] with a start and end time for every word."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        die('faster-whisper is not installed. Run: pip install faster-whisper')
    m = WhisperModel(model, device='cpu', compute_type='int8')
    segs, _ = m.transcribe(a16, language='en' if model.endswith('.en') else None, word_timestamps=True,
                           vad_filter=False, condition_on_previous_text=False, initial_prompt=prompt)
    return [{'w': w.word.strip(), 's': round(float(w.start), 3), 'e': round(float(w.end), 3), 'p': round(float(w.probability), 2)}
            for s in segs for w in s.words]


def norm(s):
    return re.sub(r"[^a-z0-9']", '', s.lower())


def find_phrase(words, phrase, nth=0):
    """Index of the first word of a spoken phrase in words.json. Mirrors template/src/lib.ts."""
    p = [norm(x) for x in phrase.split()]
    hits = [i for i in range(len(words) - len(p) + 1) if all(norm(words[i + j]['w']) == p[j] for j in range(len(p)))]
    if nth >= len(hits):
        die('cue phrase %r is not spoken (occurrence %d). Check edit/words.json.' % (phrase, nth + 1))
    return hits[nth]
