"""Mandarin lip sync: syllable times from SenseVoice, mouth shapes from pinyin.

The recogniser gives every character (and every spelled English letter) a start
time. Each syllable is split into its initial and final with pypinyin; the
initial decides how the lips start (closed for b/p/m, teeth together for
z/c/s/zh/ch/sh/j/q/x, lip on teeth for f) and the final gives the vowel pose
and how it ends (spread for -i, rounded for -u/-o, half closed for -n/-ng).
Loudness scales the opening, and the mouth rests whenever the voice stops.

Poses are (open, form, round) for ParamMouthOpenY, ParamMouthForm and
ParamRound. In this rig the lips part at MouthOpenY 0.13.
"""

import hashlib
import json
import re
import subprocess
from math import ceil
from pathlib import Path

import imageio_ffmpeg
import numpy as np

FF = imageio_ffmpeg.get_ffmpeg_exe()
RATE = 16000
ASR = Path(".work/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")
CACHE = Path(".work/lipsync-cache")

# Vowel poses: (open, form, round).
A = (0.95, 0.12, 0.0)
O = (0.6, -0.3, 0.72)
E = (0.5, 0.02, 0.0)
EH = (0.52, 0.38, 0.0)
I = (0.24, 0.78, 0.0)
IZ = (0.22, 0.42, 0.0)  # the buzzed -i of zhi/chi/shi/ri/zi/ci/si
U = (0.26, -0.5, 1.0)
V = (0.22, -0.18, 0.82)  # ü
ER = (0.44, -0.05, 0.3)
N = (0.28, 0.22, 0.0)  # tongue tip up, jaw half closed
NG = (0.38, 0.04, 0.0)
UNG = (0.32, -0.35, 0.75)  # the rounded nasal of -ong/-iong

# Final -> [(phase in the syllable, pose)]. Glides start at 0, codas sit near the end.
FINALS = {
    "a": [(0.4, A)],
    "o": [(0.4, O)],
    "e": [(0.4, E)],
    "ê": [(0.4, EH)],
    "i": [(0.4, I)],
    "u": [(0.4, U)],
    "v": [(0.4, V)],
    "er": [(0.4, ER)],
    "ai": [(0.35, A), (0.85, I)],
    "ei": [(0.3, EH), (0.85, I)],
    "ao": [(0.35, A), (0.85, U)],
    "ou": [(0.35, O), (0.85, U)],
    "an": [(0.35, A), (0.85, N)],
    "en": [(0.35, E), (0.85, N)],
    "ang": [(0.35, A), (0.85, NG)],
    "eng": [(0.35, E), (0.85, NG)],
    "ong": [(0.35, O), (0.85, UNG)],
    "ia": [(0.05, I), (0.45, A)],
    "ie": [(0.05, I), (0.45, EH)],
    "iao": [(0.05, I), (0.4, A), (0.85, U)],
    "iou": [(0.05, I), (0.45, O), (0.85, U)],
    "ian": [(0.05, I), (0.4, (0.7, 0.32, 0.0)), (0.85, N)],
    "in": [(0.3, I), (0.85, N)],
    "iang": [(0.05, I), (0.45, A), (0.85, NG)],
    "ing": [(0.3, I), (0.85, NG)],
    "iong": [(0.05, I), (0.45, O), (0.85, UNG)],
    "ua": [(0.05, U), (0.45, A)],
    "uo": [(0.1, U), (0.5, O)],
    "uai": [(0.05, U), (0.4, A), (0.85, I)],
    "uei": [(0.05, U), (0.4, EH), (0.85, I)],
    "uan": [(0.05, U), (0.45, A), (0.85, N)],
    "uen": [(0.1, U), (0.5, E), (0.85, N)],
    "uang": [(0.05, U), (0.45, A), (0.85, NG)],
    "ueng": [(0.1, U), (0.5, E), (0.85, NG)],
    "ve": [(0.05, V), (0.5, EH)],
    "van": [(0.05, V), (0.45, A), (0.85, N)],
    "vn": [(0.3, V), (0.85, N)],
}
CLOSED = (0.0, 0.0, 0.0)
INITIALS = {
    **dict.fromkeys("bpm", CLOSED),
    "f": (0.06, 0.18, 0.0),
    **dict.fromkeys(
        ["z", "c", "s", "zh", "ch", "sh", "r", "j", "q", "x"], (0.12, 0.42, 0.0)
    ),
    **dict.fromkeys("dtnl", (0.22, 0.2, 0.0)),
    **dict.fromkeys("gkh", (0.3, 0.04, 0.0)),
}
APICAL = {"z", "c", "s", "zh", "ch", "sh", "r"}

# English letters as Mandarin speakers say them: syllables of (initial, final).
LETTERS = {
    "a": [("", "ei")],
    "b": [("b", "i")],
    "c": [("x", "i")],
    "d": [("d", "i")],
    "e": [("", "i")],
    "f": [("", "ai"), ("f", "u")],
    "g": [("j", "i")],
    "h": [("", "ei"), ("q", "i")],
    "i": [("", "ai")],
    "j": [("j", "ie")],
    "k": [("k", "ei")],
    "l": [("", "ai"), ("l", "e")],
    "m": [("", "ai"), ("m", "u")],
    "n": [("", "en")],
    "o": [("", "ou")],
    "p": [("p", "i")],
    "q": [("k", "iou")],
    "r": [("", "a")],
    "s": [("", "ai"), ("s", "i")],
    "t": [("t", "i")],
    "u": [("", "iou")],
    "v": [("", "uei")],
    "w": [("d", "a"), ("b", "u"), ("l", "iou")],
    "x": [("", "ai"), ("k", "e"), ("s", "i")],
    "y": [("", "uai")],
    "z": [("z", "ei")],
}
DIGITS = "零一二三四五六七八九"
WORD_VOWELS = [
    ("ee", "i"),
    ("oo", "u"),
    ("ou", "ou"),
    ("ow", "ao"),
    ("ai", "ai"),
    ("ay", "ei"),
    ("a", "a"),
    ("e", "e"),
    ("i", "i"),
    ("o", "o"),
    ("u", "a"),
    ("y", "i"),
]
WORD_INITIALS = {
    "b": "b",
    "p": "p",
    "m": "m",
    "f": "f",
    "v": "f",
    "w": "",
    "s": "s",
    "z": "z",
    "c": "k",
    "k": "k",
    "g": "g",
    "h": "h",
    "d": "d",
    "t": "t",
    "n": "n",
    "l": "l",
    "r": "r",
    "j": "j",
    "q": "k",
    "x": "s",
    "y": "",
}


def load_pcm(path, rate=RATE):
    audio = subprocess.check_output(
        [
            FF,
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-f",
            "f32le",
            "-ac",
            "1",
            "-ar",
            str(rate),
            "-",
        ]
    )
    return np.frombuffer(audio, "<f4").copy()


def loudness(pcm, rate=RATE, hop=0.01):
    """RMS every 10 ms, scaled so that ordinary speech sits near 1."""
    n = int(rate * hop)
    a = np.pad(pcm, (0, -len(pcm) % n)).reshape(-1, n)
    rms = np.sqrt(np.mean(a * a, axis=1))
    rms = np.convolve(rms, np.ones(3) / 3, mode="same")
    voiced = rms[rms > 0.02 * rms.max()]
    ref = np.percentile(voiced, 75) if len(voiced) else 1.0
    return rms / max(ref, 1e-6)


def speech_spans(loud, hop=0.01, gap=0.3, floor=0.06):
    """Stretches of voice separated by at least `gap` seconds of quiet."""
    on = loud > floor
    spans, start, quiet = [], None, 0
    for i, v in enumerate(on):
        if v:
            if start is None:
                start = i
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet * hop >= gap:
                spans.append((start * hop, (i - quiet + 1) * hop))
                start, quiet = None, 0
    if start is not None:
        spans.append((start * hop, len(on) * hop))
    return [(a, b) for a, b in spans if b - a > 0.12]


def transcribe(pcm, spans, rate=RATE, pad=0.2):
    """Run SenseVoice on each span; return [(time, token)] in track time. Cached per span."""
    model = ASR / "model.int8.onnx"
    if not model.exists():
        raise FileNotFoundError(f"Missing {model}. See README.md (口型对齐模型).")
    CACHE.mkdir(parents=True, exist_ok=True)
    recogniser = None
    out = []
    for start, end in spans:
        t0 = max(0.0, start - pad)
        seg = pcm[int(t0 * rate) : int((end + pad) * rate)]
        key = hashlib.sha1(seg.tobytes() + b"sensevoice-int8-zh").hexdigest()[:20]
        hit = CACHE / f"{key}.json"
        if hit.exists():
            rows = json.loads(hit.read_text())
        else:
            if recogniser is None:
                import sherpa_onnx as so

                recogniser = so.OfflineRecognizer.from_sense_voice(
                    model=str(model),
                    tokens=str(ASR / "tokens.txt"),
                    num_threads=8,
                    use_itn=False,
                    language="zh",
                )
            stream = recogniser.create_stream()
            stream.accept_waveform(rate, seg)
            recogniser.decode_stream(stream)
            r = stream.result
            rows = [[round(float(t), 3), tok] for t, tok in zip(r.timestamps, r.tokens)]
            hit.write_text(json.dumps(rows, ensure_ascii=False))
        out += [(t0 + t, tok) for t, tok in rows]
    return out


def split(text):
    """One character or English token -> [(initial, final)] in strict pinyin."""
    from pypinyin import Style, lazy_pinyin

    word = text.strip().lower()
    if not word:
        return []
    if word.isdigit():
        return [s for d in word for s in split(DIGITS[int(d)])]
    if re.fullmatch(r"[a-z]", word):
        return LETTERS[word]
    if re.fullmatch(r"[a-z']+", word):
        # A spoken English word: one syllable per vowel group, led by the consonant before it.
        syl = []
        for m in re.finditer(r"([^aeiouy]*)([aeiouy]+)", word):
            lead = next(
                (WORD_INITIALS[c] for c in reversed(m.group(1)) if c in WORD_INITIALS),
                "",
            )
            vowel = next(v for k, v in WORD_VOWELS if m.group(2).startswith(k))
            syl.append((lead, vowel))
        return syl or [("", "e")]
    if not re.fullmatch(r"[㐀-鿿]", word):
        return []
    ini = lazy_pinyin(word, style=Style.INITIALS, strict=True)[0]
    fin = lazy_pinyin(word, style=Style.FINALS, strict=True)[0]
    return [(ini, fin or "e")]


def voice_end(loud, t, hop=0.01, floor=0.1, hold=4):
    """First time after t at which the voice stays below `floor` for `hold` hops."""
    i = int(t / hop)
    run = 0
    while i < len(loud):
        run = run + 1 if loud[i] < floor else 0
        if run >= hold:
            return (i - hold + 1) * hop
        i += 1
    return len(loud) * hop


def syllables(tokens, spans, loud):
    """[(time, token)] -> syllables with start, end, initial, final.

    A syllable ends at the next onset, or earlier where the voice actually stops (commas, breaths).
    """
    rows = []
    for t, tok in tokens:
        parts = split(tok)
        if parts:
            rows.append([t, tok, parts])
    out = []
    for k, (t, tok, parts) in enumerate(rows):
        span_end = next((b for a, b in spans if a - 0.25 <= t <= b + 0.1), t + 0.3)
        nxt = rows[k + 1][0] if k + 1 < len(rows) else span_end + 1
        end = min(
            nxt,
            span_end + 0.04,
            t + 0.2 * len(parts) + 0.22,
            voice_end(loud, t + 0.08) + 0.03,
        )
        end = max(end, t + 0.08)
        step = (end - t) / len(parts)
        for j, (ini, fin) in enumerate(parts):
            out.append(
                {
                    "start": t + j * step,
                    "end": t + (j + 1) * step,
                    "initial": ini,
                    "final": fin,
                    "text": tok if j == 0 else "",
                }
            )
    return out


def keys_for(s):
    """Pose keyframes [(time, pose, is_closure)] for one syllable."""
    t0, t1, ini, fin = s["start"], s["end"], s["initial"], s["final"]
    dur = t1 - t0
    if fin == "i" and ini in APICAL:
        shape = [(0.4, IZ)]
    else:
        shape = FINALS.get(fin) or FINALS.get(fin.rstrip("r")) or [(0.4, E)]
    keys = []
    if ini in ("b", "p", "m"):
        keys += [(t0 - 0.07, CLOSED, True), (t0 + 0.015, CLOSED, True)]
    elif ini in INITIALS:
        keys.append((t0 + 0.01, INITIALS[ini], False))
    for phase, pose in shape:
        at = t0 + phase * dur
        if keys and at <= keys[-1][0] + 0.025:
            at = keys[-1][0] + 0.035
        keys.append((at, pose, False))
    return keys


def mouth(syl, loud, n, fps=30, hop=0.01):
    """Per video frame arrays: open, form (vowel spread, -1..1) and round."""
    fine = 200  # Hz
    m = ceil(n / fps * fine) + 1
    tt = np.arange(m) / fine
    lv = np.interp(tt, np.arange(len(loud)) * hop, loud, right=0)
    rest = (0.0, 0.0, 0.0)
    # Keyframes over the whole track: rest in every pause, syllable poses in speech.
    keys = [(0.0, rest, False)]
    closures = []
    for k, s in enumerate(syl):
        prev_end = syl[k - 1]["end"] if k else -1
        if s["start"] - prev_end > 0.16:
            keys.append((prev_end + 0.07, rest, False))
            keys.append((s["start"] - 0.09, rest, False))
        for key in keys_for(s):
            if key[2]:
                # A closure wins over the tail of the syllable before it.
                while len(keys) > 1 and keys[-1][0] >= key[0] - 0.01:
                    keys.pop()
                closures.append(key[0])
            elif key[0] <= keys[-1][0]:
                key = (keys[-1][0] + 0.01, key[1], False)
            keys.append(key)
    keys.append((syl[-1]["end"] + 0.07 if syl else 0.1, rest, False))
    keys.append((tt[-1] + 1, rest, False))
    kt = np.array([k[0] for k in keys])
    kp = np.array([k[1] for k in keys])
    curve = np.stack([np.interp(tt, kt, kp[:, c]) for c in range(3)], 1)
    # Lips are muscles: soften the corners of the path (~20 ms).
    g = np.exp(-0.5 * (np.arange(-8, 9) / 4.0) ** 2)
    curve = np.stack(
        [
            np.convolve(np.pad(curve[:, c], 8, mode="edge"), g / g.sum(), "valid")
            for c in range(3)
        ],
        1,
    )
    # Stress: louder syllables open wider; quiet ones stay small.
    sm = np.convolve(np.pad(lv, 10, mode="edge"), np.ones(21) / 21, "valid")
    gain = np.clip(0.62 + 0.5 * sm, 0.5, 1.3)
    covered = np.zeros(m, bool)
    for s in syl:
        covered[int((s["start"] - 0.1) * fine) : int((s["end"] + 0.08) * fine)] = True
    opened = curve[:, 0] * gain
    # Voice the recogniser missed: open with the loudness and a neutral vowel.
    fallback = np.clip(0.75 * (sm - 0.08), 0, 0.85)
    opened = np.where(covered, opened, fallback)
    # Any real silence closes the mouth, whatever the text says.
    quiet = np.convolve(
        np.pad((lv < 0.04).astype(float), 6, mode="edge"), np.ones(13) / 13, "valid"
    )
    opened *= 1 - 0.9 * np.clip((quiet - 0.6) / 0.4, 0, 1)
    form = np.where(covered, curve[:, 1], 0.0)
    rnd = np.where(covered, curve[:, 2], 0.0)
    # Average into frames (box filter over each 1/30 s) so short shapes are not aliased away.
    per = fine / fps
    idx = (np.arange(n) * per).astype(int)
    w = round(per)
    out = {}
    for name, arr in (("open", opened), ("form", form), ("round", rnd)):
        c = np.cumsum(np.pad(arr, (0, w)))
        out[name] = (c[idx + w] - c[idx]) / w
    # A bilabial must be seen: its nearest frame shuts even if the closure is shorter than a frame.
    for tc in closures:
        f = round((tc + 0.03) * fps)
        if 0 <= f < n:
            out["open"][f] = min(out["open"][f], 0.03)
            out["round"][f] *= 0.5
    out["open"] = np.clip(out["open"], 0, 1)
    return out


def track(audio, n, fps=30, spans=None):
    """Audio file -> (mouth arrays per frame, syllables, loudness per 10 ms)."""
    pcm = load_pcm(audio)
    loud = loudness(pcm)
    spans = spans or speech_spans(loud)
    tokens = transcribe(pcm, spans)
    syl = syllables(tokens, spans, loud)
    return mouth(syl, loud, n, fps), syl, loud
