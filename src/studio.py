"""Offline Live2D character rendering. Run from the project root."""

import argparse
import json
from itertools import pairwise
from math import ceil, pi
from pathlib import Path

import numpy as np
from PIL import Image

import lipsync
from characters import NORMAL_VARIANTS, VARIANTS, catalog, choose
from inertia import bust_tracks, spring, wind_tracks
from narrate import LIMITS, MOODS, Performance, frame
from perform import FPS, SIZE, Encode, Stage

MODEL = "characters/gpt/chibi/model"
CLASSIC_MODEL = "characters/gpt/normal/model"
PRESETS = json.loads(Path("art/presets.json").read_text())
EXTRA = {
    "CatchX": (-1, 1),
    "CatchY": (-1, 1),
    "DropSwing": (-1, 1),
    "ScaleMark": (0, 1),
    "IrisTint": (-1, 1),
}
RANGES = {**LIMITS, **EXTRA}
TYPES = ("look", "motion", "scene")


def settings(preset="A", custom=None):
    data = {"version": 1, **dict.fromkeys(TYPES, preset), "scales": None}
    if custom is not None:
        if not isinstance(custom, dict) or set(custom) - set(data):
            raise ValueError(
                "Expected version, look, motion, scene and optional scales"
            )
        data.update(custom)
    if data["version"] != 1 or any(data[k] not in ("A", "B", "C") for k in TYPES):
        raise ValueError("Use version 1 and codes A, B or C")
    if data["scales"] is not None and not (
        isinstance(data["scales"], (float, int)) and 0 <= data["scales"] <= 1
    ):
        raise ValueError("Scale opacity must be between 0 and 1")
    return data


def follow(target, frequency, damping):
    return spring(target, frequency, damping, FPS)


def timeline(cues, t):
    """Additive accent curves. A key on one channel never resets another."""
    tracks = {}
    for key in cues.get("accents", []):
        if not np.isfinite(key["at"]) or key["at"] < 0:
            raise ValueError("Invalid accent time")
        for name, offset in key["add"].items():
            if name not in (
                "AngleX",
                "AngleY",
                "AngleZ",
                "BrowLY",
                "BrowRY",
                "Tere",
                "Sparkle",
                "EyeBallX",
                "EyeBallY",
            ):
                raise ValueError(f"Unsupported accent {name}")
            if not np.isfinite(offset):
                raise ValueError("Accent offsets must be finite")
            tracks.setdefault(name, {})[key["at"]] = offset
    for name, keys in tracks.items():
        points = sorted(keys.items())
        a = np.full_like(t, points[0][1])
        for (left, x), (right, y) in pairwise(points):
            u = np.clip((t - left) / (right - left), 0, 1)
            a += (y - x) * u * u * (3 - 2 * u)
        yield name, a


def recording(audio, cues):
    pcm = lipsync.load_pcm(audio)
    seconds = len(pcm) / lipsync.RATE
    if seconds <= 0:
        raise ValueError("Empty track")
    loud = lipsync.loudness(pcm)
    spans = [(ln["start"], ln["end"]) for ln in cues.get("lines", [])]
    spans = spans or lipsync.speech_spans(loud)
    syl = lipsync.syllables(lipsync.transcribe(pcm, spans), spans, loud)
    mouth = lipsync.mouth(syl, loud, ceil(seconds * FPS), FPS)
    perf = Performance(seconds, mouth, syl, loud, cues)
    # Explicit winks take priority. Suppress a whole colliding blink rather
    # than splicing a partial blink into the opening of the other eye.
    active = np.where(perf.blink > 0)[0]
    for indices in np.split(active, np.where(np.diff(active) > 1)[0] + 1):
        if len(indices) and np.any(perf.wink[max(0, indices[0] - 3) : indices[-1] + 4]):
            perf.blink[indices] = 0
    return perf


class Take:
    """Precompute all secondary motions, so seeks and offline renders agree."""

    def __init__(self, perf, cues, choice, *, character="gpt"):
        self.n = perf.n
        t = np.arange(perf.n) / FPS
        face = PRESETS[choice["look"]]["style"]
        motion = PRESETS[choice["motion"]]["acting"]
        rows = [perf.values(i) for i in range(perf.n)]
        p = {k: np.array([r[k] for r in rows]) for k in LIMITS}
        # Preserve the phonetic timing, including the closures before b/p/m.
        speak = perf.speaking
        smile = motion["smile"]
        p["MouthForm"] += smile * (1 - 0.79 * np.minimum(1, p["MouthOpenY"] / 0.28))
        p["IrisTint"] = np.full(perf.n, face["tint"])
        scales = choice["scales"] if choice["scales"] is not None else face["scales"]
        p["ScaleMark"] = np.full(perf.n, scales)
        p["Tere"] = face["blush"] + p["Tere"] * (0.62 if smile < 0 else 0.85)
        for eye in "LR":
            p["Eye" + eye + "Open"] *= face["lid"]
            p["Eye" + eye + "Smile"] += 0.62 * smile
            p["Brow" + eye + "Y"] += (
                smile * 0.40 + (0.06 if eye == "L" else -0.06) * speak
            )
        for k in ("EyeBallX", "EyeBallY"):
            p[k] *= motion["gaze"]
        p["EyeBallY"] -= motion["chin"] * 0.047
        # A faster inhalation, a short hold and a slower release. Keep the
        # anticipation that was already aligned to each line by Performance.
        u = (t / motion["cycle"] + 0.15) % 1
        air = np.minimum(np.clip(u / 0.30, 0, 1), np.clip((0.91 - u) / 0.5, 0, 1))
        prep = perf.breath - (0.5 + 0.45 * np.sin(2 * pi * 0.23 * t))
        p["Breath"] = 0.12 + 0.68 * air**2 * (3 - 2 * air) + prep * 0.55
        p["AngleX"] += (motion["drift"] - 1) * perf.dx
        p["AngleY"] += (
            (motion["nod"] - 1) * perf.nod
            + motion["chin"]
            + (motion["drift"] - 1) * perf.dy
            + 1.6 * (p["Breath"] - 0.5)
        )
        p["AngleZ"] = p["AngleZ"] * motion["drift"] + motion["tilt"] * (
            0.65 + 0.35 * speak
        )
        p["Sparkle"] = face["star"] + p["Sparkle"] * 0.61 + 0.13 * perf.lift
        if character == "claude":
            # Let the brows and lids carry the expression during a pause.
            # Smooth the attention shift without delaying the actual blink.
            focus = follow(perf.f["focus"] + .35 * perf.f["ponder"], 2.4, .95)
            inquiry = follow(perf.f["inquiry"], 2.7, .92)
            for side in "LR":
                p[f"Eye{side}Open"] *= .91 - .035 * focus - .035 * inquiry
                p[f"Eye{side}Smile"] *= .69
                p[f"Brow{side}Angle"] = .56 * p[f"Brow{side}Angle"] + .10
                brow = p[f"Brow{side}Y"] * .7 + (.08 if side == "L" else -.025) * inquiry
                p[f"Brow{side}Y"] = follow(brow, 3.5, .91)
            p["EyeBallY"] = .76 * p["EyeBallY"] - .19 - .09 * focus
            # Suppress residual vowel shapes and mood offsets at closed lips.
            # Preserve explicit smiles and the short softening at a wink.
            spoken = np.clip(p["MouthOpenY"] / .18, 0, 1)
            happy = np.maximum(0, perf.f["happy"] - MOODS["neutral"]["happy"])
            rest = .34 * perf.wink + .30 * happy - .24 * perf.f["sad"]
            form = p["MouthForm"] - .18 * (1 - .3 * p["Round"])
            p["MouthForm"] = rest + (form - rest) * spoken**2 * (3 - 2 * spoken)
            p["Tere"] *= .38
            p["Sparkle"] *= .50
        for k, offset in timeline(cues, t):
            p[k] += offset
        for k, lim in {"AngleX": 18, "AngleY": 13, "AngleZ": 19}.items():
            p[k] = np.clip(p[k], -lim, lim)
        # Delayed shoulder, two-stage side hair, independent pendant and tuft.
        gain = motion["spring"]
        yaw, tilt, nod = p["AngleX"], p["AngleZ"], p["AngleY"]
        shoulder = follow(0.11 * yaw + 0.65 * p["BodyAngleX"], 1.4, 0.88)
        p["BodyAngleX"] = shoulder
        drive = yaw + 0.59 * tilt + 0.45 * shoulder
        root = follow(drive, 2.45, 0.69)
        tip = follow(root, 1.6, 0.56)
        p["HairSide"] = gain * (
            0.043 * (tip - drive) - 0.013 * tilt + 0.03 * np.sin(t * 2.4)
        )
        hook = yaw - 0.48 * tilt
        p["DropSwing"] = gain * 0.083 * (follow(hook, 1.83, 0.40) - hook)
        impulse = tilt - 0.7 * nod + 0.35 * yaw
        p["HairFront"] = gain * (
            0.088 * (follow(impulse, 2.85, 0.39) - impulse)
            + 0.16 * (p["Breath"] - 0.5)
            + 0.08 * np.sin(t * 3.15)
        )
        # Pin star centres to the irises. Only the separate white glints lag.
        for axis in "XY":
            glance = p["EyeBall" + axis]
            p["Catch" + axis] = gain * (
                1.35 * (follow(glance, 3.9, 0.54) - glance) - 0.38 * glance
            )
        p["CatchY"] += 0.26 * (follow(perf.blink, 4.6, 0.53) - perf.blink)
        self.track = {k: np.clip(v, *RANGES[k]) for k, v in p.items()}
        if p.keys() != RANGES.keys() or not all(
            np.isfinite(v).all() for v in self.track.values()
        ):
            raise ValueError("Incomplete or invalid animation")

    def values(self, i):
        return {k: float(v[i]) for k, v in self.track.items()}


def background(code, size):
    with Image.open(Path("art/scenes") / f"{code}.png") as img:
        return img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)


def lesson_scene(code, presenter="GPT 娘"):
    """Keep the left-hand diagrams readable and the chosen set behind the actor."""
    from lesson import Lesson

    scene = Lesson(presenter=presenter)
    u = np.clip((np.arange(SIZE) - 32) / 370, 0.0, 1.0)
    fade = np.rint(255 * u**2 * (3 - 2 * u)).astype(np.uint8)
    mask = Image.fromarray(np.tile(fade, (SIZE, 1)))
    scene.background.paste(background(code, SIZE), (1920 - SIZE, 0), mask)
    return scene


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="Show installed characters and variants")
    ap.add_argument("--character", help="Character ID (default: gpt)")
    variants = ap.add_mutually_exclusive_group()
    variants.add_argument("--classic", action="store_true", help="Alias for --variant normal")
    variants.add_argument("--variant", choices=VARIANTS)
    ap.add_argument("--preset", choices=PRESETS, default="A")
    ap.add_argument("--settings", type=Path, help="JSON saved by the chooser")
    for name in TYPES:
        ap.add_argument("--" + name, choices=PRESETS)
    ap.add_argument("--scales", type=float, help="Scale opacity, 0 to 1")
    ap.add_argument(
        "--wind", type=float,
        help="Strength from -1 (blow left) to 1 (blow right), normally off",
    )
    ap.add_argument(
        "--wind-speed", type=float,
        help="Gust tempo from 0 (off) to 3, default 1. Alone, implies --wind 1.",
    )
    ap.add_argument(
        "--bust",
        type=float,
        default=1.0,
        help="Normal and rose chest inertia, 0 to 2 (default: 1, 0 disables)",
    )
    ap.add_argument("--audio", type=Path, default=Path("art/story.wav"))
    ap.add_argument(
        "--lesson", action="store_true", help="Illustrated sample lesson, 1920 × 1080"
    )
    ap.add_argument("--cues", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--size", type=int, default=SIZE)
    ap.add_argument("--still", type=float, help="Sample at time in seconds")
    args = ap.parse_args()
    if not 0 <= args.bust <= 2:
        ap.error("--bust must be between 0 and 2")
    if args.wind is None:
        args.wind = 1.0 if args.wind_speed is not None else 0.0
    if args.wind_speed is None:
        args.wind_speed = 1.0
    if not 0 <= args.wind_speed <= 3:
        ap.error("--wind-speed must be between 0 and 3")
    if not -1 <= args.wind <= 1:
        ap.error("--wind must be between -1 and 1")
    if args.list:
        for item in catalog().values():
            print(item.key, item.variant, item.name, item.model, sep="\t")
        return
    if not args.out:
        ap.error("--out is required for rendering")
    # Preserve the original no-selector invocation of studio.py.
    variant = args.variant or ("normal" if args.character or args.classic else "chibi")
    actor = choose(ap, args.character or "gpt", variant)
    if not 128 <= args.size <= SIZE or args.size % 2:
        ap.error("Size must be even and between 128 and 1080")
    if args.out.suffix not in ((".mp4", ".webm") if args.still is None else (".png",)):
        ap.error("Use MP4 for a scene, WebM for alpha, or --still SECONDS with PNG")
    if args.lesson:
        if args.audio.resolve() != Path("art/story.wav").resolve():
            ap.error("--lesson is timed to art/story.wav")
        if args.out.suffix == ".webm" or args.size != SIZE:
            ap.error("--lesson supports full-size MP4 or a PNG still")
        args.cues = args.cues or Path("art/stage-cues.json")
    choice = settings(
        args.preset, json.loads(args.settings.read_text()) if args.settings else None
    )
    choice.update({k: getattr(args, k) for k in TYPES if getattr(args, k)})
    if args.scales is not None:
        choice = settings(custom={**choice, "scales": args.scales})
    print(choice, flush=True)
    cues = json.loads(args.cues.read_text()) if args.cues else {}
    take = Take(recording(args.audio, cues), cues, choice, character=actor.key)
    take.track.update(wind_tracks(take.track, args.wind, FPS, speed=args.wind_speed))
    if actor.variant in NORMAL_VARIANTS:
        take.track.update(bust_tracks(take.track, args.bust, FPS))
    lesson = lesson_scene(choice["scene"], actor.name) if args.lesson else None
    size = (1920, SIZE) if lesson else (args.size, args.size)
    bg = None
    if not lesson and args.out.suffix != ".webm":
        bg = background(choice["scene"], args.size)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    stage = Stage(actor.model)
    try:

        def draw(i):
            im = frame(stage, take.values(i), args.size)
            if lesson:
                return lesson.compose(im, i / FPS)
            return Image.alpha_composite(bg, im) if bg is not None else im

        if args.still is not None:
            draw(max(0, min(take.n - 1, round(FPS * args.still)))).save(args.out)
        else:
            enc = Encode(args.out, size, args.audio)
            try:
                for i in range(take.n):
                    enc.put(draw(i))
            finally:
                enc.close()
            print(f"{take.n} frames", args.out)
    finally:
        stage.close()


if __name__ == "__main__":
    run()
