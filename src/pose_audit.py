"""Compare two Cubism rigs using identical phonemes and head poses."""

import argparse
import json
from contextlib import contextmanager
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from characters import CLASSIC_MODELS, choose, model_id
from lesson import cream, dark, label, mint, sky
from perform import DEFAULT_MODEL, Stage, live2d

# Fixed test fixtures for the three parameters, independent of ASR and audio.
VOWELS = {
    "闭口": (0, 0, 0),
    "A": (0.95, 0.12, 0),
    "I": (0.24, 0.78, 0),
    "U": (0.26, -0.50, 1),
    "E": (0.50, 0.02, 0),
    "O": (0.60, -0.30, 0.72),
}


class FaceRegions:
    """Place the test windows from the same source landmarks used by the rig."""

    def __init__(self, folder):
        source = Path(folder).resolve().parent / "art" / "rig.json"
        config = json.loads(source.read_text(encoding="utf-8"))
        ox, oy, s = config["frame"]
        origin, scale = np.array([ox, oy]) * 1.08, s * 1.08
        self.eyes = origin + scale * np.asarray(config["eyes"])
        self.eye_scale = scale * np.asarray(config["eyeScale"][:2])
        lo, hi = self.eyes[:, 1].min(), self.eyes[:, 1].max()
        margin = round(50 + 45 * self.eye_scale[1])
        self.eye_rows = slice(round(lo) - margin, round(hi) + margin)
        brow = origin[1] + scale * min(y for _, y in config["brows"])
        chin = origin[1] + scale * config["chin"]
        self.face = (self.eyes[:, 0].mean(), (brow + chin) / 2, (chin - brow + 160) / 340)
        mx, my, sx, sy = config["mouth"]
        # Mouth samples use a 3000px canvas instead of the 1080px pose sheet.
        self.mouth = (3 * (ox + s * mx), 3 * (oy + s * my), s * max(sx, sy) * 1.35)

    @classmethod
    def load(cls, folder):
        if model_id(folder) in ("ClaudeChan-Normal", "ClaudeChan-Chibi"):
            return cls(folder)
        return None

    @staticmethod
    def tile(image, centre, size):
        x, y, scale = centre
        w, h = size
        left, top = round(x - w * scale / 2), round(y - h * scale / 2)
        box = (left, top, left + round(w * scale), top + round(h * scale))
        return image.crop(box).resize(size, Image.Resampling.LANCZOS)


@contextmanager
def camera(folder, size):
    stage = Stage(folder, n=size)
    try:
        # Explicitly write *all* parameters on each frame, even physics outputs.
        default = {k[5:]: stage.m.GetParamDefaultById(k) for k in stage.ids}
        yield stage, default
    finally:
        # Multiple offscreen GL contexts are created in this process.
        live2d.glRelease()
        stage.close()


def vowel_sheet(models, out, titles=None):
    sheet = Image.new("RGB", (1404, 410), dark)
    d = ImageDraw.Draw(sheet)
    label(d, (24, 32), "口型对照  /  同一组发音参数", 25)
    for row, (model, title) in enumerate(zip(models, titles or ("原版", "分层版"))):
        regions = FaceRegions.load(model)
        box = (1404, 1228, 1612, 1372) if model_id(model) in CLASSIC_MODELS else (1424, 1713, 1632, 1857)
        y = 98 + row * 148
        label(d, (24, y + 72), title, 23, (sky, mint)[row])
        with camera(model, 3000) as (stage, default):
            for j, (name, (a, f, r)) in enumerate(VOWELS.items()):
                x = 116 + j * 212
                if row == 0:
                    label(d, (x + 104, 73), name, 23, cream, "mm")
                frame = stage.draw(dict(default, MouthOpenY=a, MouthForm=f, Round=r))
                tile = regions.tile(frame, regions.mouth, (208, 144)) if regions else frame.crop(box)
                sheet.paste(tile, (x, y))
    sheet.save(out / "vowels.png")


def comparison_sheet(models, out, titles=None):
    sheet = Image.new("RGB", (1556, 785), dark)
    d = ImageDraw.Draw(sheet)
    examples = [(-30, "I"), (0, "O"), (30, "A")]
    for row, (model, title) in enumerate(zip(models, titles or ("原版", "分层与转头试验版"))):
        regions = FaceRegions.load(model)
        top = 255 if model_id(model) in CLASSIC_MODELS else 384
        y = 48 + row * 388
        label(d, (18, y - 26), title, 22, (sky, mint)[row])
        label(d, (1532, y - 26), "向左  I     /     正面  O     /     向右  A", 18, cream, "rm")
        with camera(model, 1080) as (stage, default):
            for j, (yaw, vowel) in enumerate(examples):
                a, f, r = VOWELS[vowel]
                pose = dict(default, AngleX=yaw, MouthOpenY=a, MouthForm=f, Round=r)
                frame = stage.draw(pose)
                tile = (regions.tile(frame, regions.face, (510, 340)) if regions else
                        frame.crop((290, top, 800, top + 340)))
                sheet.paste(tile, (9 + j * 514, y), tile)
    sheet.save(out / "comparison.jpg", quality=96, subsampling=0)


def determinants(vertices, indices):
    a, b, c = vertices[indices].transpose(1, 0, 2)
    u, v = b - a, c - a
    return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]


def audit(folder, out):
    sheet = Image.new("RGB", (1544, 1110), dark)
    d = ImageDraw.Draw(sheet)
    label(d, (20, 29), "转头与俯仰", 26)
    label(d, (1512, 29), "ParamAngleX    −30     /     0     /     +30", 19, sky, "rm")
    result = dict(model=model_id(folder), poses=0, flips=0, blink_delta=[], yaw={})
    offset = -132 if result["model"] in CLASSIC_MODELS else 0
    regions = FaceRegions.load(folder)
    eye_rows = regions.eye_rows if regions else slice(420 + offset, 620 + offset)
    with camera(folder, 1080) as (stage, default):
        model = stage.m
        names = model.GetDrawableIds()
        result["meshes"] = len(names)
        indices = {
            name: np.asarray(model.GetDrawableIndices(i)).reshape(-1, 3)
            for i, name in enumerate(names)
        }

        def geometry():
            return {
                name: np.asarray(model.GetDrawableVertices(i)).reshape(-1, 2)
                for i, name in enumerate(names)
            }

        stage.paint(default)
        rest = geometry()
        areas = {k: determinants(v, indices[k]) for k, v in rest.items()}
        for yaw, pitch in product((-30, -15, 0, 15, 30), (30, 0, -30)):
            pose = dict(default, AngleX=yaw, AngleY=pitch)
            for j, (a, f, r) in enumerate(VOWELS.values()):
                frame = stage.draw(dict(pose, MouthOpenY=a, MouthForm=f, Round=r))
                result["poses"] += 1
                mesh = geometry()
                for k, v in mesh.items():
                    area = determinants(v, indices[k])
                    if not np.isfinite(area).all():
                        raise ValueError(f"Nonfinite vertices: {k} at {yaw}, {pitch}")
                    result["flips"] += int(np.count_nonzero(area * areas[k] < 0))
                if j != 0:
                    continue
                if pitch == 0:
                    # Sample the sclera geometry, not the unmasked iris or painted lashes.
                    widths = {}
                    for side in "RL":
                        k = "MeshSclera" + side
                        widths[side] = round(float(np.ptp(mesh[k][:, 0]) / np.ptp(rest[k][:, 0])), 4)
                    result["yaw"][str(yaw)] = widths
                if yaw in (-30, 0, 30):
                    x, y = 12 + (yaw // 30 + 1) * 508, 60 + (1 - pitch // 30) * 346
                    tile = (regions.tile(frame, regions.face, (504, 342)) if regions else
                            frame.crop((294, 387 + offset, 798, 729 + offset)))
                    sheet.paste(tile, (x, y), tile)
                    d.rounded_rectangle((x + 7, y + 7, x + 101, y + 37), radius=7, fill=dark)
                    label(d, (x + 54, y + 21), f"Y {pitch:+d}", 17, mint, "mm", True)
            # A full blink must hide both moving irises even during speech.
            closed = dict(pose, EyeLOpen=0, EyeROpen=0, MouthOpenY=0.6, Sparkle=1)
            eyes = []
            for direction in (-1, 1):
                im = stage.draw(dict(closed, EyeBallX=direction))
                eyes.append(np.asarray(im)[eye_rows, 280:820, :3].astype(float))
            result["blink_delta"].append(round(float(np.abs(eyes[0] - eyes[1]).mean()), 5))
    sheet.save(out / f"{result['model']}-angles.jpg", quality=96, subsampling=0)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--character", help="Compare the chibi and normal variants")
    parser.add_argument("--baseline")
    parser.add_argument("--model")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.character:
        if args.model or args.baseline:
            parser.error("Use --character or --baseline/--model")
        models = tuple(choose(parser, args.character, key).model for key in ("chibi", "normal"))
        args.out = args.out or Path("output") / f"{args.character}-audit"
    else:
        models = (args.baseline or DEFAULT_MODEL, args.model or "output/GPTChan-Speech")
        args.out = args.out or Path("output/study")
    args.out.mkdir(parents=True, exist_ok=True)
    titles = ("Q 版", "正常版") if args.character else None
    vowel_sheet(models, args.out, titles)
    comparison_sheet(models, args.out, titles)
    reports = [audit(folder, args.out) for folder in models]
    (args.out / "audit.json").write_text(json.dumps(reports, indent=2) + "\n")
    for report in reports:
        print(report)
        if report["flips"] or max(report["blink_delta"]) >= 0.15:
            raise SystemExit(f"Inspect {report['model']} in {args.out}")


if __name__ == "__main__":
    main()
