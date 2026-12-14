"""Publish local choice sheets and the standalone preview for the Stage rig."""

import base64
import json
from io import BytesIO
from itertools import product
from pathlib import Path

from PIL import Image, ImageDraw

from lesson import font
from perform import FPS, Stage
from studio import (
    MODEL,
    PRESETS,
    SIZE,
    Take,
    background,
    frame,
    lesson_scene,
    recording,
    settings,
)

OUT = Path("characters/gpt/chibi/choices")
TIMES = (0.1, 4.3, 5.53, 26.8)
CANVAS = "#15172c"
COLORS = ("#b0dafa", "#85ebea", "#ffbace")
SELECTED = Path("characters/gpt/chibi/preview")


def uri(im, size):
    buf = BytesIO()
    im.resize((size, size), Image.Resampling.LANCZOS).save(
        buf, "WEBP", quality=90, method=4
    )
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def sheet(cards, tag, key):
    # The same two timestamps and framing for all columns.
    im = Image.new("RGB", (1576, 878), CANVAS)
    d = ImageDraw.Draw(im)
    for i, (k, meta) in enumerate(PRESETS.items()):
        x, accent = 16 + 516 * i, COLORS[i]
        d.rounded_rectangle((x, 19, x + 49, 68), radius=14, fill=accent)
        d.text((x + 24, 42), k, fill=CANVAS, font=font(29, True), anchor="mm")
        d.text((x + 66, 41), meta["title"], fill="#faf6ff", font=font(30), anchor="lm")
        detail = meta[key] if key else ("淡紫", "冰蓝", "桃粉")[i] + " · 鳞片"
        d.text((x + 501, 42), detail, fill=accent, font=font(22), anchor="rm")
        im.paste(cards[k][1].resize((510, 510), Image.Resampling.LANCZOS), (x, 90))
        im.paste(cards[k][0].crop((292, 414, 802, 684)), (x, 604))
    im.save(OUT / tag, quality=96, subsampling=0)


def star_atlas(stage, take, frames):
    """A phone-sized proof of the selected take with the matching lecture frame."""
    SELECTED.mkdir(parents=True, exist_ok=True)
    t = 16.5
    actor = frame(stage, take.values(round(t * FPS)), SIZE)
    hero = lesson_scene("A").compose(actor, t)
    hero.save(SELECTED / "lesson.png")
    im = Image.new("RGB", (1152, 1480), CANVAS)
    im.paste(hero.resize((1152, 648), Image.Resampling.LANCZOS))
    d = ImageDraw.Draw(im)
    for i, (picture, name) in enumerate(zip(frames, ("平视", "讲解", "侧看", "眨眼"))):
        x, y = 12 + i % 2 * 570, 648 + i // 2 * 410
        d.text((x + 8, y + 27), name, font=font(27), fill="#fff6e7", anchor="lm")
        d.text(
            (x + 550, y + 29),
            f"{TIMES[i]:05.2f} s",
            font=font(21, True),
            fill=COLORS[0],
            anchor="rm",
        )
        im.paste(picture.crop((263, 382, 821, 736)), (x, y + 56))
    im.save(SELECTED / "A.jpg", quality=96, subsampling=0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cues = json.loads(Path("art/stage-cues.json").read_text())
    perf = recording("art/story.wav", cues)
    scene = {k: background(k, SIZE) for k in PRESETS}
    stage = Stage(MODEL)
    cards, faces = {}, {}
    data = {
        "sets": PRESETS,
        "frames": {},
        "scenes": {k: uri(v, 800) for k, v in scene.items()},
    }
    try:
        for look, motion, scales in product(PRESETS, PRESETS, (0, 1)):
            choice = settings(look, {"motion": motion, "scales": 0.97 * scales})
            take = Take(perf, cues, choice)
            frames = [frame(stage, take.values(round(t * FPS)), SIZE) for t in TIMES]
            normal = int(PRESETS[look]["style"]["scales"] > 0)
            if look == motion and scales == normal:
                cards[look] = [Image.alpha_composite(scene[look], f) for f in frames]
                if look == "A":
                    star_atlas(stage, take, cards[look])
                cards[look][1].save(OUT / (look + ".png"))
                (OUT / (look + ".json")).write_text(
                    json.dumps(settings(look), indent=2) + "\n"
                )
            if motion == "A" and scales == 1:
                faces[look] = [Image.alpha_composite(scene["A"], f) for f in frames]
            data["frames"][look + motion + str(scales)] = [uri(f, 700) for f in frames]
    finally:
        stage.close()
    sheet(cards, "choose.jpg", "motion")
    sheet(faces, "scales.jpg", None)
    mixed = settings("A", {"scene": "B", "scales": 0.97})
    (OUT / "AAB-scales.json").write_text(json.dumps(mixed, indent=2) + "\n")
    template = Path("src/chooser.html").read_text()
    html = template.replace(
        "/*PREVIEWS*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    )
    (OUT / "choose.html").write_text(html)


if __name__ == "__main__":
    main()
