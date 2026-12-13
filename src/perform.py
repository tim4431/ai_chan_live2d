"""Drive a Cubism model in a headless OpenGL context, using speech or a periodic idle."""

import os
from pathlib import Path
from math import sin, cos, pi, exp, ceil
import subprocess
import imageio_ffmpeg
import numpy as np
from PIL import Image

os.environ["SDL_VIDEODRIVER"] = "offscreen"
os.environ["PYOPENGL_PLATFORM"] = "egl"
os.environ.setdefault("XDG_CACHE_HOME", str(Path(".work").resolve()))
import pygame as pg
from OpenGL import GL
import live2d

FF = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30
SIZE = 1080
DEFAULT_MODEL = "GPTChan-Dragon"


class Stage:
    def __init__(self, folder=DEFAULT_MODEL, n=SIZE):
        self.n = n
        pg.display.init()
        pg.display.gl_set_attribute(pg.GL_ALPHA_SIZE, 8)
        pg.display.set_mode((n, n), pg.OPENGL | pg.DOUBLEBUF | pg.HIDDEN)
        live2d.init()
        live2d.glInit()
        self.m = live2d.Model()
        self.m.LoadModelJson(str(next(Path(folder).resolve().glob("*.model3.json"))))
        self.m.Resize(n, n)
        self.m.SetAutoBreath(False)
        self.m.SetAutoBlink(False)
        self.ids = set(self.m.GetParamIds())

    def paint(self, values, background=(0, 0, 0, 0)):
        self.m.Update(1 / FPS)
        for k, v in values.items():
            if "Param" + k in self.ids:
                self.m.SetParamById("Param" + k, v)
        live2d.clearBuffer(*background)
        self.m.Draw()

    def draw(self, values):
        self.paint(values)
        buf = GL.glReadPixels(0, 0, self.n, self.n, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        return Image.frombytes(
            "RGBa", (self.n, self.n), buf, "raw", "RGBa", 0, -1
        ).convert("RGBA")

    def close(self):
        del self.m
        live2d.dispose()
        pg.quit()


def envelope(path):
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
            "24000",
            "-",
        ]
    )
    s = np.frombuffer(audio, "<f4")
    n = ceil(len(s) / 800)
    a = np.pad(s, (0, n * 800 - len(s))).reshape(-1, 800)
    rms = np.sqrt(np.mean(a * a, axis=1))
    peak = max(0.0001, np.percentile(rms, 97))
    normalized = np.clip((rms / peak - 0.045) * 1.1, 0, 1) ** 0.72
    # Give the mouth a short anticipation, with a faster close in speech gaps.
    smooth = np.convolve(np.pad(normalized, (1, 1)), [0.32, 0.52, 0.16], mode="valid")
    energy = abs(np.fft.rfft(a * np.hanning(800), axis=1))
    high = energy[:, 42:150].sum(axis=1) / (energy[:, 3:150].sum(axis=1) + 0.01)
    form = np.convolve(
        np.pad(np.clip((high - 0.22) * 2, -0.6, 0.8), (2, 2)),
        [0.1, 0.2, 0.4, 0.2, 0.1],
        mode="valid",
    )
    # Low, compact resonances favour a rounded vowel over a broad smile.
    form *= np.minimum(1, smooth * 5)
    return smooth, form


def pulse(x, w):
    return exp(-((x / w) ** 2))


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def hold(t, start, end, attack=0.24, release=0.32):
    return ease(1 + (t - start) / attack) * ease(1 + (end - t) / release)


def performance(t, amp=0, form=0, story=False, idle=False):
    # Look to the graphic with the eyes first and let the head catch up.
    # At a blink the downstroke is faster than the return; a wink holds.
    a = t * pi / 4
    if story:
        beats = [(4.32, 6.0), (10.84, 13.38), (16.65, 18.2), (20.66, 21.9)]

        def glance(time):
            return sum(hold(time, start, end, 0.13, 0.19) for start, end in beats)

        gaze = glance(t)
        turn = sum(
            hold(t, start + 0.19, end + 0.11, 0.28, 0.36) for start, end in beats
        )
        inquiry = hold(t, 0.93, 2.95, 0.4, 0.5)
        soft = hold(t, 6.1, 7.3) + hold(t, 11.95, 13.65) + hold(t, 22.3, 23.46)
        bright = (
            hold(t, 2.96, 3.49)
            + hold(t, 8.32, 9.37)
            + hold(t, 18.98, 19.77)
            + hold(t, 23.89, 24.7)
        )
        happy = (
            hold(t, 6.32, 7.38)
            + hold(t, 14.3, 15.05)
            + hold(t, 24.83, 27.57, 0.42, 0.4)
        )
        joy = hold(t, 6.91, 7.19, 0.14, 0.23) + hold(t, 27.03, 27.28, 0.15, 0.19)
        wink = hold(t, 26.23, 26.49, 0.12, 0.19)
        sparkle = (
            hold(t, 3.04, 3.42, 0.16, 0.24) * 0.5
            + hold(t, 26.13, 26.6, 0.23, 0.27) * 0.84
        )
        blinks = (
            0.61,
            3.69,
            5.76,
            9.83,
            10.16,
            13.68,
            15.25,
            18.34,
            20.17,
            23.48,
            25.21,
        )
        blink = max(hold(t, b, b + 0.042, 0.076, 0.137) for b in blinks)
        # Emphases follow phrases; the head settles after each accent.
        nod = sum(
            5 * pulse(t - b + 0.16, 0.22) - 6 * pulse(t - b - 0.09, 0.16)
            for b in (
                1.04,
                3.4,
                4.35,
                6.63,
                8.25,
                9.81,
                11.58,
                14.54,
                16.35,
                19.52,
                21.85,
                23.1,
                24.6,
                26.43,
            )
        )
        focus = hold(t, 3.95, 5.43) + hold(t, 15.92, 17.83) + hold(t, 20.62, 21.72)
    else:
        wink = joy = sparkle = focus = soft = 0
        blink = max(hold(t % 8, b, b + 0.04, 0.078, 0.143) for b in (2.56, 6.27))
        gaze = 0.28 * hold(t % 8, 3.13, 4.1, 0.13, 0.16)
        turn = 0.26 * hold(t % 8, 3.32, 4.24, 0.31, 0.34)
        inquiry = 0.25 * hold(t % 8, 3.28, 4.18)
        happy = 0.56 * hold(t % 8, 5.76, 7.07)
        bright = 0.32 * hold(t % 8, 1.08, 1.73)
        nod = 0 if idle else 2.1 * sin(4.7 * t) + 1.2 * sin(6 * t)
    smile = 0.07 + 0.82 * happy + 0.11 * soft
    raised = (
        0.42 * bright + 0.18 * smile - 0.16 * focus + 0.08 * sin(2 * a) + 0.14 * amp
    )
    opened = (
        1
        + 0.205 * bright
        + 0.083 * inquiry
        - 0.13 * soft
        - 0.11 * focus
        - 0.14 * happy
        + 0.022 * sin(2 * a)
    )
    lid = opened * (1 - blink) * (1 - joy)
    # Keep the head's drift smaller than the shift during a deliberate glance.
    tilt = 5.5 * cos(a) + 2.1 * sin(2 * a) - 11 * inquiry + 9 * happy + 6 * wink
    shape = max(
        -1, min(1, 0.17 + 0.59 * happy - 0.27 * focus - 0.29 * inquiry + 0.56 * form)
    )
    return dict(
        AngleX=4.8 * sin(a) + 2 * sin(3 * a) - 15 * turn + 2.2 * inquiry,
        AngleY=3.6 * sin(2 * a + 0.3) + nod + 3 * bright + 2 * inquiry - 3 * joy,
        AngleZ=tilt,
        BodyAngleX=3.7 * sin(a - 0.42) + 1.3 * sin(2 * a) - 2.4 * turn,
        EyeLOpen=lid + 0.14 * wink,
        EyeROpen=lid * (1 - wink),
        EyeLSmile=smile,
        EyeRSmile=max(smile, wink),
        EyeBallX=0.09 * sin(a) - 0.87 * gaze + 0.22 * turn + 0.2 * inquiry,
        EyeBallY=0.08 * cos(2 * a) + 0.18 * bright + 0.37 * inquiry - 0.2 * focus,
        BrowLY=min(1, raised + 0.72 * inquiry + 0.25 * wink - 0.16 * soft),
        BrowRY=raised - 0.23 * inquiry - 0.31 * wink + 0.16 * soft,
        BrowLAngle=0.48 * inquiry - 0.34 * focus + 0.19 * happy,
        BrowRAngle=0.32 * inquiry - 0.24 * focus + 0.17 * happy,
        MouthOpenY=min(1, (0.94 + 0.045 * happy) * amp),
        MouthForm=shape,
        Round=max(0, min(1, (-form - 0.01) * 1.42 + 0.19 * inquiry - 0.22 * happy))
        * min(1, 4 * amp),
        HairSide=0.26 * cos(a - 0.75)
        + 0.16 * sin(3 * a - 0.35)
        - 0.34 * turn
        - 0.017 * tilt,
        HairFront=0.33 * sin(2 * a - 0.34)
        + 0.22 * cos(3 * a)
        + 0.026 * nod
        - 0.19 * turn,
        Breath=0.5 + 0.47 * sin(2 * a - 0.3),
        Tere=0.105 + 0.43 * happy + 0.17 * bright + 0.14 * joy,
        Sparkle=sparkle,
    )


class Encode:
    def __init__(self, file, size, audio=None, start=0.0, seconds=None):
        command = [
            FF,
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-s",
            f"{size[0]}x{size[1]}",
            "-pix_fmt",
            "rgba",
            "-framerate",
            str(FPS),
            "-i",
            "-",
        ]
        if audio:
            command += ["-ss", f"{start:.3f}", "-i", str(audio), "-map", "0:v", "-map", "1:a:0"]
        if seconds:
            command += ["-t", f"{seconds:.3f}"]
        if str(file).endswith(".webm"):
            command += [
                "-c:v",
                "libvpx-vp9",
                "-b:v",
                "0",
                "-crf",
                "23",
                "-row-mt",
                "1",
                "-threads",
                "8",
                "-tile-columns",
                "2",
                "-speed",
                "4",
                "-auto-alt-ref",
                "0",
                "-pix_fmt",
                "yuva420p",
                "-c:a",
                "libopus",
                "-b:a",
                "112k",
            ]
        else:
            command += [
                "-c:v",
                "libx264",
                "-threads",
                "8",
                "-crf",
                "16",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-ar",
                "48000",
            ]
        self.pipe = subprocess.Popen(command + [str(file)], stdin=subprocess.PIPE)

    def put(self, frame):
        self.pipe.stdin.write(frame.tobytes())

    def close(self):
        self.pipe.stdin.close()
        if self.pipe.wait():
            raise RuntimeError("encoder failed")


def run():
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--audio", type=Path, help="Speech file accepted by FFmpeg")
    source.add_argument("--text", type=Path, help="UTF-8 script, one sentence per line")
    parser.add_argument("--speaker", type=int, default=9)
    parser.add_argument("--speed", type=float, default=1.06)
    parser.add_argument("--out", type=Path, default=Path("output/idle.webm"))
    source.add_argument(
        "--lesson", action="store_true", help="Render the illustrated sample lesson"
    )
    source.add_argument(
        "--character",
        action="store_true",
        help="Render its matching transparent character track",
    )
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.suffix not in [".mp4", ".webm"]:
        parser.error("Use .webm or .mp4")
    if args.lesson or args.character:
        args.audio = Path("art/story.wav")
    if args.text:
        from voice import speak

        args.audio = args.out.with_suffix(".wav")
        speak(
            args.text.read_text(encoding="utf-8").splitlines(),
            args.audio,
            args.speaker,
            args.speed,
        )
    scene = None
    if args.lesson:
        from lesson import Lesson

        scene = Lesson()
    elif args.out.suffix == ".mp4":
        from lesson import Portrait

        scene = Portrait(args.audio.with_suffix(".json") if args.text else None)
    if args.audio:
        amp, form = envelope(args.audio)
    else:
        amp = form = np.zeros(8 * FPS)
    stage = Stage(args.model)
    enc = Encode(args.out, (1920, 1080) if args.lesson else (SIZE, SIZE), args.audio)
    if args.lesson:
        scene.compose(stage.draw(performance(0.8, 0.48, 0.12, True)), 0.8).save(
            args.out.with_suffix(".png")
        )
    for i, (level, shape) in enumerate(zip(amp, form)):
        t = i / FPS
        values = performance(
            t, level, shape, args.lesson or args.character, not args.audio
        )
        frame = stage.draw(values)
        if scene:
            frame = scene.compose(frame, t)
        enc.put(frame)
        if i % 120 == 0:
            print(i, len(amp), flush=True)
    enc.close()
    stage.close()


if __name__ == "__main__":
    run()
