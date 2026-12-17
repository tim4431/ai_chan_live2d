"""Compare gust speeds on one held pose, with a close-up of the front lock."""

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from characters import NORMAL_VARIANTS, choose
from inertia import bust_tracks, wind_tracks
from lesson import font
from perform import FF, FPS, SIZE, Stage
from studio import Take, background, frame, recording, settings

PANELS = (
    (0, "无风", "#d3dce9"),
    (0.55, "慢速阵风   0.55×", "#94e1dd"),
    (2, "快速阵风   2×", "#ffcb95"),
)
WIDTH, GAP = 720, 12


def loop_indices(tracks):
    """Choose a 5–7 second interval with matching position and velocity at the seam."""
    motion = np.stack([v for track in tracks for v in track.values()], axis=1)
    state = np.column_stack((motion, 2 * np.gradient(motion, axis=0)))
    starts, lengths = np.mgrid[FPS : len(state) - 7 * FPS, 5 * FPS : 7 * FPS : 2]
    error = np.linalg.norm(state[starts] - state[starts + lengths], axis=2)
    ix = np.unravel_index(error.argmin(), error.shape)
    return np.arange(starts[ix], starts[ix] + lengths[ix], 2)


def preview(actor):
    cues = json.loads(Path("art/stage-cues.json").read_text())
    take = Take(
        recording(Path("art/story.wav"), cues), cues, settings(), character=actor.key
    )
    take.track.update(bust_tracks(take.track, 1, FPS))
    pose = take.values(round(0.1 * FPS))
    frozen = {key: np.full(take.n, value) for key, value in pose.items()}
    tracks = [wind_tracks(frozen, 1, FPS, speed=s) if s else {} for s, _, _ in PANELS]
    samples = loop_indices(tracks)
    # The plot and the magnified top lock share the very same Cubism channel.
    curves = np.array(
        [t.get("HairFront", frozen["HairFront"])[samples] for t in tracks]
    )
    curves -= pose["HairFront"]
    peak = np.argmax(np.abs(curves[1] - curves[2]))
    base = Image.new("RGB", (3 * WIDTH + 4 * GAP, 1224), "#161a28")
    draw = ImageDraw.Draw(base)
    chart = []
    origins = [GAP + j * (WIDTH + GAP) for j in range(3)]
    for x, (_, title, ink), curve in zip(origins, PANELS, curves):
        draw.text((x + WIDTH // 2, 39), title, font=font(40), anchor="mm", fill=ink)
        draw.text((x + 12, 1164), "发梢偏移", font=font(30), anchor="lm", fill=ink)
        xs = np.linspace(x + 160, x + WIDTH - 16, len(samples))
        points = list(zip(xs, 1194 - curve * 72))
        chart.append(points)
        draw.line((xs[0], 1194, xs[-1], 1194), fill="#435065", width=2)
        draw.line(points, fill=ink, width=4, joint="curve")

    dest = actor.preview
    dest.mkdir(exist_ok=True, parents=True)
    scene = background("A", SIZE)
    left, top = (392, 28) if actor.key == "claude" else (422, 24)
    stage = Stage(actor.model)
    try:

        def tile(values):
            return Image.alpha_composite(scene, frame(stage, values, SIZE))

        still = tile(pose)
        args = [
            FF,
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{base.width}x{base.height}",
            "-framerate",
            str(FPS // 2),
            "-i",
            "-",
            "-filter_complex",
            "scale=iw/2:ih/2:flags=lanczos,split[a][b];"
            "[a]palettegen=stats_mode=full[p];"
            "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
            "-loop",
            "0",
            str(dest / "wind-speed.gif"),
        ]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
            for index, sample in enumerate(samples):
                board = base.copy()
                d = ImageDraw.Draw(board)
                for x, track, points in zip(origins, tracks, chart):
                    updates = {k: float(v[sample]) for k, v in track.items()}
                    layer = tile({**pose, **updates}) if updates else still
                    board.paste(layer.crop((180, 8, 900, 700)), (x, 84))
                    detail = layer.crop((left, top, left + 240, top + 108))
                    board.paste(
                        detail.resize((WIDTH, 324), Image.Resampling.LANCZOS), (x, 784)
                    )
                    d.circle(points[index], 9, fill="white")
                if index == peak:
                    board.save(dest / "wind-speed.png")
                encoder.stdin.write(board.tobytes())
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, args)
    finally:
        stage.close()
    print(actor.key, len(samples), "frames,", dest / "wind-speed.gif")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--character", required=True)
    parser.add_argument("--variant", choices=NORMAL_VARIANTS, default="normal")
    args = parser.parse_args()
    preview(choose(parser, args.character, args.variant))
