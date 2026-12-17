"""Render two synchronized passes of the same take to inspect garment inertia."""

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw
import numpy as np

from characters import NORMAL_VARIANTS, choose
from inertia import bust_tracks
from lesson import font
from perform import Encode, Stage, FPS, FF
from studio import Take, background, frame, recording, settings


def preview(actor, strength):
    cues = json.loads(Path("art/stage-cues.json").read_text())
    audio = Path("art/story.wav")
    take = Take(recording(audio, cues), cues, settings(), character=actor.key)
    tracks = bust_tracks(take.track, strength, FPS)
    first, last = 455, 548
    movie = actor.preview / "motion.mp4"
    actor.preview.mkdir(parents=True, exist_ok=True)
    width = 720
    scene = background("A", width)
    board = Image.new("RGBA", (width * 2 + 8, width + 68), "#161a28")
    d = ImageDraw.Draw(board)
    for i, title in enumerate(("关闭", f"回弹 × {strength:g}")):
        d.text(
            (width // 2 + (width + 8) * i, 31),
            title,
            anchor="mm",
            fill=("#cbd3e6", "#ffdaae")[i],
            font=font(32),
        )
    stage = Stage(actor.model)
    try:
        cloth = list(stage.m.GetDrawableIds()).index("MeshBodice")
        encoder = Encode(movie, board.size, audio, first / FPS, (last - first) / FPS)
        largest = 0
        try:
            for i in range(first, last):
                pose = take.values(i)
                samples = []
                for j in range(2):
                    pose.update({k: float(t[i]) * j for k, t in tracks.items()})
                    layer = frame(stage, pose, width)
                    if not j:
                        # Use the breathing, unsprung mesh, not a static crop.
                        # Cubism uses y-up. Allow three pixels for Lanczos filtering.
                        v = np.asarray(stage.m.GetDrawableVertices(cloth)).reshape(
                            -1, 2
                        )
                        xy = (v * [1, -1] + 1) * (width / 2)
                        left, top = np.floor(xy.min(axis=0)).astype(int) - 3
                        right, bottom = np.ceil(xy.max(axis=0)).astype(int) + 3
                    samples.append(np.asarray(layer).astype(np.int16))
                    board.paste(
                        Image.alpha_composite(scene, layer), ((width + 8) * j, 68)
                    )
                delta = np.abs(samples[0] - samples[1]).max(axis=2)
                region = delta[top:bottom, left:right]
                if np.count_nonzero(delta) != np.count_nonzero(region):
                    raise ValueError(f"Changes outside the bodice at frame {i}")
                largest = max(largest, int(np.sum(delta > 8)))
                encoder.put(board)
            if largest <= 200:
                raise ValueError("No visible spring response in the preview")
        finally:
            encoder.close()
    finally:
        stage.close()
    subprocess.run(
        [
            FF,
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(movie),
            "-filter_complex",
            "fps=20,scale=924:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];"
            "[b][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
            "-loop",
            "0",
            str(movie.with_suffix(".gif")),
        ],
        check=True,
    )
    print(actor.key, last - first, "paired frames, peak changed pixels", largest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--character", required=True)
    parser.add_argument("--variant", choices=NORMAL_VARIANTS, default="normal")
    parser.add_argument("--bust", type=float, default=1.0)
    args = parser.parse_args()
    if not 0 < args.bust <= 2:
        parser.error("The right-hand preview needs positive strength, at most 2")
    preview(choose(parser, args.character, args.variant), args.bust)
