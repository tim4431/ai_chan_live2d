"""GPT chan narrating any voice track: lip sync from the words, acting from cues.

    .venv/bin/python src/narrate.py --audio voice.wav --out output/x.webm
    .venv/bin/python src/narrate.py --audio voice.wav --cues cues.json --size 540 --out output/x.webm
    .venv/bin/python src/narrate.py --audio voice.wav --cues cues.json --still 12.4 30 --out output/check.png

Cues (all optional; without them she still lip-syncs, blinks and nods to the voice):
    {"lines": [{"start": 0.8, "end": 6.26, "text": "大家好……", "mood": "smug", "wink": false}],
     "looks": [26.6, {"t": 70.3, "dur": 1.6}],          # glance at the content, then back to the viewer
     "look_at": {"x": -0.85, "y": 0.2},                    # where the content is (eye units; -x = screen left)
     "seed": 7}
Moods: neutral, smug, happy, excited, think, sad, pout, surprised. "！" "？" "……" in a line's text add
an accent, a questioning tilt or a soft pause at the matching place.
"""

import json
import random
from math import ceil, pi
from pathlib import Path

import numpy as np
from PIL import Image

import lipsync
from perform import DEFAULT_MODEL, FPS, SIZE, Encode, Stage, hold

FEATURES = (
    "happy",
    "bright",
    "inquiry",
    "focus",
    "soft",
    "smug",
    "sad",
    "pout",
    "sparkle",
    "ponder",
)
MOODS = {
    "neutral": {"happy": 0.24},
    "smug": {"smug": 1.0, "happy": 0.2},
    "happy": {"happy": 1.0},
    "excited": {"bright": 1.0, "happy": 0.5, "sparkle": 0.8},
    "think": {"inquiry": 0.45, "focus": 0.3, "ponder": 1.0},
    "sad": {"sad": 1.0},
    "pout": {"pout": 1.0, "sad": 0.3},
    "surprised": {"bright": 1.3, "inquiry": 0.35},
}
LOOK_AT = {"x": -0.85, "y": 0.2}
# Parameter ranges of both GPT chan models (src/rig.py).
LIMITS = {
    **dict.fromkeys(["AngleX", "AngleY", "AngleZ"], (-30.0, 30.0)),
    "BodyAngleX": (-10.0, 10.0),
    **dict.fromkeys(["EyeLOpen", "EyeROpen"], (0.0, 1.28)),
    **dict.fromkeys(
        ["Breath", "EyeLSmile", "EyeRSmile", "MouthOpenY", "Round", "Sparkle", "Tere"],
        (0.0, 1.0),
    ),
    **dict.fromkeys(
        [
            "BrowLAngle",
            "BrowLY",
            "BrowRAngle",
            "BrowRY",
            "EyeBallX",
            "EyeBallY",
            "HairFront",
            "HairSide",
            "MouthForm",
        ],
        (-1.0, 1.0),
    ),
}


def smooth_noise(rng, n, freqs, amp):
    """Sum of slow sinusoids with random phases: drift that never visibly repeats."""
    t = np.arange(n) / FPS
    out = np.zeros(n)
    for f in freqs:
        out += np.sin(2 * pi * f * rng.uniform(0.8, 1.25) * t + rng.uniform(0, 2 * pi))
    return amp * out / len(freqs) ** 0.5


def blink_times(rng, duration, forced):
    times, t = [], rng.uniform(0.4, 1.6)
    while t < duration:
        if all(abs(t - f) > 0.7 for f in forced):
            times.append(t)
            if rng.random() < 0.12:  # now and then a double blink
                times.append(t + 0.32)
        t += 1.5 + rng.gammavariate(2.0, 1.05)
    return sorted(times + list(forced))


def saccades(rng, n):
    """Small gaze jumps every 0.5-2 s, eased over ~50 ms."""
    x, y = np.zeros(n), np.zeros(n)
    t, cx, cy = 0.0, 0.0, 0.0
    while t * FPS < n:
        nt = t + rng.uniform(0.5, 2.0)
        nx, ny = rng.uniform(-0.08, 0.08), rng.uniform(-0.06, 0.05)
        a, b = int(t * FPS), min(n, int(nt * FPS))
        ramp = np.clip((np.arange(b - a) + 1) / 2.0, 0, 1)
        x[a:b] = cx + (nx - cx) * ramp
        y[a:b] = cy + (ny - cy) * ramp
        t, cx, cy = nt, nx, ny
    return x, y


def text_marks(line, syl):
    """Times of ！？…… inside a line, placed on the syllable before them."""
    text = line.get("text", "")
    spoken = [c for c in text if lipsync.split(c)]
    inside = [s for s in syl if line["start"] - 0.1 <= s["start"] <= line["end"] + 0.1]
    marks = []
    count = 0
    for i, c in enumerate(text):
        if lipsync.split(c):
            count += 1
            continue
        kind = {"！": "bang", "!": "bang", "？": "ask", "?": "ask", "…": "soft"}.get(c)
        if not kind or (kind == "soft" and i and text[i - 1] == "…"):
            continue
        if inside and spoken:
            k = min(
                len(inside) - 1, max(0, round(count / len(spoken) * len(inside)) - 1)
            )
            at = inside[k]["end"] if count else inside[0]["start"] - 0.3
        else:
            at = line["start"] + (line["end"] - line["start"]) * count / max(
                1, len(spoken)
            )
        marks.append((kind, at))
    return marks


class Performance:
    def __init__(self, duration, mouth, syl, loud, cues=None, seed=7):
        cues = cues or {}
        self.n = n = ceil(duration * FPS)
        self.mouth = mouth
        rng = random.Random(cues.get("seed", seed))
        nrng = np.random.default_rng(cues.get("seed", seed))
        t = np.arange(n) / FPS
        lines = cues.get("lines") or [
            {"start": a["start"], "end": b["end"], "mood": "neutral"}
            for a, b in self.phrases(syl)
        ]
        # Mood features: neutral underneath, each line's mood eased in just before it starts.
        f = {k: np.full(n, MOODS["neutral"].get(k, 0.0)) for k in FEATURES}
        speaking = np.zeros(n)
        for ln in lines:
            w = np.array(
                [hold(x, ln["start"] - 0.2, ln["end"] + 0.45, 0.35, 0.55) for x in t]
            )
            mood = MOODS.get(ln.get("mood", "neutral"), MOODS["neutral"])
            for k in FEATURES:
                f[k] = f[k] * (1 - w) + mood.get(k, 0.0) * w
            speaking = np.maximum(
                speaking, [hold(x, ln["start"], ln["end"], 0.15, 0.3) for x in t]
            )
        # Punctuation: an accent at ！, a tilt at ？, a softer face at ……; a wink if asked.
        self.wink = np.zeros(n)
        accents = []
        for ln in lines:
            for kind, at in text_marks(ln, syl):
                if kind == "bang":
                    f["bright"] += 0.55 * np.array(
                        [hold(x, at - 0.3, at + 0.35, 0.18, 0.4) for x in t]
                    )
                    accents.append((at - 0.12, 1.0))
                elif kind == "ask":
                    f["inquiry"] += 0.6 * np.array(
                        [hold(x, at - 0.7, at + 0.3, 0.3, 0.45) for x in t]
                    )
                else:
                    f["soft"] += 0.7 * np.array(
                        [hold(x, at - 0.1, at + 0.5, 0.2, 0.35) for x in t]
                    )
            if ln.get("wink"):
                e = ln["end"]
                self.wink = np.maximum(
                    self.wink, [hold(x, e - 0.05, e + 0.3, 0.12, 0.2) for x in t]
                )
        self.f = f
        self.speaking = speaking
        # Nods on the stressed syllable that opens each phrase; louder phrases nod more.
        for first, last in self.phrases(syl):
            head = [
                s for s in syl if first["start"] <= s["start"] <= first["start"] + 0.7
            ]
            peak = max(
                head,
                key=lambda s: loud[min(len(loud) - 1, int((s["start"] + 0.06) * 100))],
            )
            level = loud[min(len(loud) - 1, int((peak["start"] + 0.06) * 100))]
            accents.append(
                (peak["start"], float(np.clip(0.45 + 0.4 * level, 0.5, 1.1)))
            )
        self.nod = np.zeros(n)
        self.lift = np.zeros(n)
        for at, a in accents:
            self.nod += a * (
                3.6 * np.exp(-(((t - at + 0.14) / 0.2) ** 2))
                - 4.6 * np.exp(-(((t - at - 0.1) / 0.17) ** 2))
            )
            self.lift += a * np.exp(-(((t - at) / 0.25) ** 2))
        # Glances at the content: eyes first, head after; a blink rides on the eye movement.
        at = {**LOOK_AT, **cues.get("look_at", {})}
        self.gaze, self.turn = np.zeros(n), np.zeros(n)
        self.look_x, self.look_y = at["x"], at["y"]
        forced = []
        for lk in cues.get("looks", []):
            lt, dur = (
                (lk, 1.2)
                if isinstance(lk, (int, float))
                else (lk["t"], lk.get("dur", 1.2))
            )
            self.gaze = np.maximum(
                self.gaze, [hold(x, lt, lt + dur, 0.13, 0.2) for x in t]
            )
            self.turn = np.maximum(
                self.turn, [hold(x, lt + 0.15, lt + dur + 0.1, 0.3, 0.38) for x in t]
            )
            forced.append(lt - 0.02)
        blinks = blink_times(rng, duration, forced)
        self.blink = np.zeros(n)
        for b in blinks:
            a, z = max(0, int((b - 0.1) * FPS)), min(n, int((b + 0.3) * FPS))
            self.blink[a:z] = np.maximum(
                self.blink[a:z], [hold(x, b, b + 0.04, 0.076, 0.137) for x in t[a:z]]
            )
        # Life: slow head and body drift, a little more sway while talking, small gaze jumps.
        self.dx = smooth_noise(
            nrng, n, (0.07, 0.13, 0.23), 3.4
        ) + speaking * smooth_noise(nrng, n, (0.35, 0.6), 2.4)
        self.dy = smooth_noise(nrng, n, (0.06, 0.11, 0.19), 2.2)
        self.dz = smooth_noise(
            nrng, n, (0.05, 0.09, 0.17), 3.4
        ) + speaking * smooth_noise(nrng, n, (0.3, 0.5), 1.6)
        self.body = smooth_noise(nrng, n, (0.05, 0.1), 2.6)
        self.sx, self.sy = saccades(rng, n)
        self.sx *= 1 - self.gaze
        self.breath = 0.5 + 0.45 * np.sin(2 * pi * 0.23 * t)
        for ln in lines:  # breathe in before speaking
            self.breath += 0.35 * np.array(
                [hold(x, ln["start"] - 0.5, ln["start"] - 0.05, 0.25, 0.2) for x in t]
            )

    @staticmethod
    def phrases(syl, gap=0.2):
        out, first = [], None
        for k, s in enumerate(syl):
            if first is None:
                first = s
            nxt = syl[k + 1] if k + 1 < len(syl) else None
            if nxt is None or nxt["start"] - s["end"] > gap:
                out.append((first, s))
                first = None
        return out

    def values(self, i):
        g = {k: float(v[i]) for k, v in self.f.items()}
        happy, bright, inquiry, focus, soft = (
            g["happy"],
            g["bright"],
            g["inquiry"],
            g["focus"],
            g["soft"],
        )
        smug, sad, pout, sparkle, ponder = (
            g["smug"],
            g["sad"],
            g["pout"],
            g["sparkle"],
            g["ponder"],
        )
        gaze, turn, blink, wink = (
            self.gaze[i],
            self.turn[i],
            self.blink[i],
            self.wink[i],
        )
        nod, lift, talk = self.nod[i], self.lift[i], self.speaking[i]
        op, vf, vr = (float(self.mouth[k][i]) for k in ("open", "form", "round"))
        speech = min(1.0, op / 0.3)
        smile = 0.07 + 0.82 * happy + 0.11 * soft + 0.3 * smug
        opened = (
            1
            + 0.2 * bright
            + 0.08 * inquiry
            - 0.13 * soft
            - 0.1 * focus
            - 0.14 * happy
            - 0.2 * smug
            - 0.24 * sad
            - 0.12 * pout
        )
        lid = max(0.0, opened) * (1 - blink)
        tilt = (
            self.dz[i]
            - 10 * inquiry
            + 8 * happy
            + 5 * smug
            + 7 * pout
            - 3 * sad
            + 6 * wink
        )
        raised = 0.42 * bright + 0.18 * smile - 0.16 * focus + 0.22 * lift - 0.2 * sad
        mood_form = (
            0.17
            + 0.59 * happy
            + 0.45 * smug
            - 0.6 * sad
            - 0.4 * pout
            - 0.27 * focus
            - 0.29 * inquiry
        )
        form = mood_form * (1 - 0.45 * speech) + 0.85 * vf
        rnd = vr + 0.35 * pout * (1 - speech)
        v = dict(
            AngleX=self.dx[i] - 14 * turn + 2.2 * inquiry + 2 * smug,
            AngleY=self.dy[i]
            + nod
            + 3 * bright
            + 2 * inquiry
            + 4 * smug
            - 5 * sad
            - 2 * pout
            + 2.5 * turn
            + 2 * ponder,
            AngleZ=tilt,
            BodyAngleX=self.body[i] - 2.4 * turn + 0.6 * self.dx[i] * talk,
            EyeLOpen=lid + 0.14 * wink,
            EyeROpen=lid * (1 - wink),
            EyeLSmile=min(1.0, smile),
            EyeRSmile=min(1.0, max(smile, wink)),
            EyeBallX=self.sx[i]
            + self.look_x * gaze
            + 0.22 * turn
            + 0.2 * inquiry
            - 0.35 * ponder,
            EyeBallY=self.sy[i]
            + self.look_y * gaze
            + 0.18 * bright
            + 0.37 * inquiry
            - 0.2 * focus
            + 0.4 * ponder
            - 0.25 * sad
            - 0.15 * soft,
            BrowLY=min(
                1.0,
                raised
                + 0.72 * inquiry
                + 0.35 * smug
                + 0.25 * wink
                - 0.16 * soft
                + 0.3 * pout,
            ),
            BrowRY=raised
            - 0.23 * inquiry
            - 0.05 * smug
            - 0.31 * wink
            + 0.16 * soft
            + 0.3 * pout,
            BrowLAngle=0.48 * inquiry
            - 0.34 * focus
            + 0.19 * happy
            + 0.5 * sad
            + 0.4 * pout,
            BrowRAngle=0.32 * inquiry
            - 0.24 * focus
            + 0.17 * happy
            + 0.5 * sad
            + 0.4 * pout,
            MouthOpenY=min(1.0, op),
            MouthForm=max(-1.0, min(1.0, form)),
            Round=max(0.0, min(1.0, rnd)),
            HairSide=0.03 * self.dx[i] - 0.34 * turn - 0.017 * tilt,
            HairFront=0.04 * self.dy[i] + 0.026 * nod - 0.19 * turn,
            Breath=float(np.clip(self.breath[i], 0, 1)),
            Tere=0.105 + 0.43 * happy + 0.17 * bright + 0.12 * smug + 0.45 * pout,
            Sparkle=min(1.0, sparkle + 0.3 * self.wink[i]),
        )
        return {k: float(np.clip(x, *LIMITS[k])) for k, x in v.items()}


def frame(stage, values, size):
    """Draw one frame; downscale in premultiplied alpha so the edges stay clean."""
    from OpenGL import GL

    stage.paint(values)
    n = stage.n
    buf = GL.glReadPixels(0, 0, n, n, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
    im = Image.frombytes("RGBa", (n, n), buf, "raw", "RGBa", 0, -1)
    if size != n:
        im = im.resize((size, size), Image.LANCZOS, reducing_gap=2.0)
    return im.convert("RGBA")


def run():
    from argparse import ArgumentParser

    ap = ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--audio", type=Path, required=True, help="speech track (any FFmpeg format)"
    )
    ap.add_argument(
        "--cues",
        type=Path,
        help="JSON with lines, moods and looks (see the module docstring)",
    )
    ap.add_argument(
        "--out",
        type=Path,
        required=True,
        help=".webm (transparent), .mp4, or .png with --still",
    )
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument(
        "--size",
        type=int,
        default=SIZE,
        help="output side in pixels (rendered at 1080)",
    )
    ap.add_argument(
        "--start", type=float, default=0.0, help="render from this time (s)"
    )
    ap.add_argument("--seconds", type=float, help="render only this long")
    ap.add_argument(
        "--still",
        type=float,
        nargs="+",
        help="write PNG frames at these times instead of a video",
    )
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument(
        "--no-audio", action="store_true", help="leave the speech out of the video file"
    )
    a = ap.parse_args()
    cues = json.loads(a.cues.read_text(encoding="utf-8")) if a.cues else {}
    pcm = lipsync.load_pcm(a.audio)
    loud = lipsync.loudness(pcm)
    duration = cues.get("duration") or len(pcm) / lipsync.RATE
    n = ceil(duration * FPS)
    if cues.get("lines"):
        spans = [(ln["start"], ln["end"]) for ln in cues["lines"]]
    else:
        spans = lipsync.speech_spans(loud)
    syl = lipsync.syllables(lipsync.transcribe(pcm, spans), spans, loud)
    mouth = lipsync.mouth(syl, loud, n, FPS)
    print(f"{len(syl)} syllables in {len(spans)} spans, {n} frames", flush=True)
    perf = Performance(duration, mouth, syl, loud, cues, a.seed)
    stage = Stage(a.model)
    if a.still:
        # Physics needs a run-up: settle for half a second before each still.
        for t in a.still:
            i = min(n - 1, round(t * FPS))
            for k in range(max(0, i - 15), i + 1):
                im = frame(stage, perf.values(k), a.size)
            p = a.out.with_name(f"{a.out.stem}-{t:.2f}.png")
            im.save(p)
            print(p)
        stage.close()
        return
    first = round(a.start * FPS)
    last = n if a.seconds is None else min(n, first + round(a.seconds * FPS))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    enc = Encode(
        a.out,
        (a.size, a.size),
        None if a.no_audio else a.audio,
        start=a.start,
        seconds=(last - first) / FPS,
    )
    for k in range(max(0, first - 15), first):
        stage.paint(perf.values(k))
    for i in range(first, last):
        enc.put(frame(stage, perf.values(i), a.size))
        if (i - first) % 300 == 0:
            print(f"  {i / FPS:7.1f} s / {last / FPS:.1f} s", flush=True)
    enc.close()
    stage.close()
    print(a.out)


if __name__ == "__main__":
    run()
