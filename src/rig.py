"""Build a native Cubism 3 bundle from named SVG groups on a 1000-unit stage."""

import argparse
from types import SimpleNamespace
from image2live2d.irr.schema import PhysicsRig
from image2live2d.backends.live2d.physics3 import physics3
from itertools import product
from pathlib import Path
from math import sin, cos, pi
from io import BytesIO
import json
import xml.etree.ElementTree as ET
import numpy as np
import resvg_py
from PIL import Image
from psd_tools import PSDImage
from image2live2d.backends.live2d.moc3_emit import (
    EmitMesh,
    EmitPart,
    EmitParam,
    build_moc3,
)
from image2live2d.backends.live2d.moc3_binary import write_moc3

NAME = "GPTChan"
OUT = Path(NAME)
SCALE = 2
SIZE = 4096


def param(name, keys, default=0):
    return EmitParam("Param" + name, keys[0], keys[-1], default, keys)


params = [param("Angle" + c, [-30, 0, 30]) for c in "XYZ"]
params += [param(f"Eye{c}Open", [0, 0.18, 0.65, 1, 1.28], 1) for c in "LR"]
params += [param("EyeBall" + c, [-1, 1]) for c in "XY"]
params += [param("Eye" + c + "Smile", [0, 1]) for c in "LR"]
params += [param("Brow" + c + axis, [-1, 1]) for c in "LR" for axis in ("Y", "Angle")]
params += [param("Round", [0, 1])]
params += [
    param("MouthOpenY", [0, 0.13, 1]),
    param("MouthForm", [-1, 0, 1]),
    param("BodyAngleX", [-10, 10]),
    param("Breath", [0, 1]),
    param("HairFront", [-1, 1]),
    param("HairSide", [-1, 1]),
    param("Tere", [0, 1]),
    param("Sparkle", [0, 1]),
]
ids = {p.id[5:]: i for i, p in enumerate(params)}


def dump(file, obj):
    (OUT / file).write_text(json.dumps(obj, ensure_ascii=False, indent=2))


def layers():
    root = ET.parse("art/" + NAME + ".svg").getroot()
    defs = ET.tostring(root[0], encoding="unicode")
    for group in root[1:]:
        name = group.attrib["id"]
        group.attrib.pop("display", None)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" stroke-linejoin="round" stroke-linecap="round">{defs}{ET.tostring(group, encoding="unicode")}</svg>'
        im = Image.open(
            BytesIO(
                resvg_py.svg_to_bytes(
                    svg_string=svg, zoom=SCALE, skip_system_fonts=True
                )
            )
        ).convert("RGBA")
        b = im.getbbox()
        assert b, name
        yield name, b, im.crop(b)


def gutter(img):
    # Dilate the texture's RGB into transparent texels for bilinear filtering.
    # Leave alpha untouched. Straight-alpha textures otherwise acquire dark seams.
    pixels = np.pad(np.asarray(img), ((6, 6), (6, 6), (0, 0)))
    valid = pixels[:, :, 3] != 0
    for _ in range(5):
        for axis, sign in [(0, 1), (0, -1), (1, 1), (1, -1)]:
            mask = np.roll(valid, sign, axis) & ~valid
            pixels[mask, :3] = np.roll(pixels[:, :, :3], sign, axis)[mask]
            valid |= mask
    return Image.fromarray(pixels)


def pack(data):
    atlas = Image.new("RGBA", (SIZE, SIZE))
    placement = {}
    x = y = pad = 12
    bottom = 0
    for n, b, img in sorted(data, key=lambda row: -row[2].height):
        if x + img.width + pad > SIZE:
            x = pad
            y = bottom + pad
        bottom = max(y + img.height, bottom)
        assert bottom + pad <= SIZE
        atlas.paste(gutter(img), (x - 6, y - 6))
        placement[n] = (x, y)
        x += img.width + pad
    atlas.save(OUT / "atlas.png")
    return placement


def bindings(name):
    use = ["AngleX", "AngleY", "AngleZ"]
    side = name[-1]
    if name.startswith(("Lash", "Waterline", "Sclera")):
        use += ["Eye" + side + "Open", "Eye" + side + "Smile"]
    elif name.startswith("Brow"):
        use += ["Brow" + side + "Y", "Brow" + side + "Angle"]
    elif name.startswith(("Iris", "Glimmer")):
        use += ["EyeBallX", "EyeBallY"]
        if name.startswith("Glimmer"):
            use += ["Sparkle"]
    if name.startswith(("Mouth", "Lip")):
        use += ["MouthOpenY", "MouthForm", "Round"]
    if name == "HeadBody":
        use += ["BodyAngleX", "Breath", "HairSide"]
    if name == "Drop":
        use += ["HairSide"]
    if name == "TopLock":
        use += ["HairFront"]
    if name == "Blush":
        use += ["Tere"]
    return use


def smooth(v):
    q = np.clip(v, 0, 1)
    return q * q * (3 - 2 * q)


def pose(n, x, y, p):
    x, y = (x - 19.72) / 0.766, (y - 39.44) / 0.766

    def emit(X, Y, opacity=1):
        return 19.72 + 0.766 * X, 39.44 + 0.766 * Y, opacity

    yaw, pitch, roll = [p["Angle" + axis] / 30 for axis in "XYZ"]
    opacity = 1.0
    side = n[-1]
    # Use mirrored local coordinates for anatomically symmetric lids.
    if n.startswith(("Lash", "Sclera", "Waterline", "Brow", "Iris", "Glimmer")):
        u = x if side == "R" else 1274 - x
        dy = 0 if side == "R" else -2
        v = y - dy
        if n.startswith("Brow"):
            y = (
                y
                - 20 * p["Brow" + side + "Y"]
                - (u - 499) * 0.29 * p["Brow" + side + "Angle"]
            )
        elif n.startswith(("Iris", "Glimmer")):
            if n.startswith("Glimmer") and NAME == "GPTChan-Dragon":
                # For this model Sparkle dilates the pupil about the iris centre.
                # Only the eyelid mask can hide the star.
                x = x + (x - (531 if side == "R" else 743)) * 0.19 * p["Sparkle"]
                y = y + (v - 606) * 0.14 * p["Sparkle"]
            else:
                opacity = p.get("Sparkle", 1.0)
            x = x + 15 * p["EyeBallX"]
            y = y - 9 * p["EyeBallY"]
        else:
            opened = p["Eye" + side + "Open"]
            smile = p["Eye" + side + "Smile"]
            arch = np.clip(1 - ((u - 517) / 70) ** 2, 0, 1)
            shut = 613 + arch * (12 - 37 * smile) + (u - 517) * 0.02
            top = 595 - 24 * arch
            if n.startswith("Sclera"):
                # At closure the mask contracts onto the lash contour. The iris
                # itself never flattens, even on the last frame of the blink.
                # Extra eye opening lifts the top lid only. Align the mask's
                # lower edge to the waterline at both normal and wide poses.
                y = (
                    shut
                    + (v - shut) * min(1.0, max(0.01, opened))
                    + np.minimum(0, v - shut) * max(0.0, opened - 1.0)
                    - smile * opened * 9 * arch
                    + dy
                )
                opacity = min(1, opened / 0.18)
            elif n.startswith("Lash"):
                # Shift the line as a curve; retain its weight as the lid falls.
                y = (
                    top
                    + (shut - top) * (1 - opened)
                    + (v - top) * (0.62 + 0.38 * min(opened, 1))
                    + dy
                )
                y -= smile * opened * 7 * arch
            else:
                y = (
                    shut
                    + (v - shut) * min(1.0, opened)
                    - smile * opened * 10 * arch
                    + dy
                )
                opacity = min(1, opened / 0.55)
    elif n.startswith(("Mouth", "Lip")):
        a, f, r = p["MouthOpenY"], p["MouthForm"], p["Round"]
        corner = np.minimum(((x - 639) / (22 if n == "MouthLine" else 33)) ** 2, 1.0)
        if n == "MouthLine":
            opacity = max(0, 1 - a / 0.13)
            y = y - 8 * f * corner
        elif n == "LipLight":
            y = y + 27 * a + 3 * r
        else:
            opacity = min(1, a / 0.13)
            y = 722 + (y - 722) * (0.045 + 0.94 * a) - f * 8 * corner - 3 * a + r * 2
        x = 639 + (x - 639) * (0.85 + 0.28 * f + 0.12 * a) * (1 - 0.51 * r)
    elif n == "Blush":
        opacity = p["Tere"]
    elif n == "TopLock":
        x = x + 35 * p["HairFront"] * smooth((141 - y) / 133)
    elif n == "Drop":
        x = x + (0.15 * p["HairSide"] - 0.1 * roll) * (y - 658).clip(0)
    # Face dome and skull share the same projected surface at all layer boundaries.
    u, v = (x - 631) / 411, (y - 500) / 451
    depth = np.maximum(0, 1 - 0.92 * u * u - 0.85 * v * v)
    tx = x + yaw * (9 + 51 * depth) - u * yaw * yaw * 12
    ty = y - pitch * (6 + 31 * depth) - v * pitch * pitch * 7 + yaw * u * v * 6
    a = -roll * 0.142
    rx = 635 + (tx - 635) * cos(a) - (ty - 680) * sin(a)
    ry = 680 + (tx - 635) * sin(a) + (ty - 680) * cos(a)
    if n == "HeadBody":
        # Anchor the costume at the bottom and soften turns along the jaw, neck
        # and outer lengths of the hair. Use a distinct spring on the loose strands.
        edge = smooth((abs(x - 630) - 144) / 188)
        weight = 1 - smooth((y - 731 + edge * 126) / (203 + edge * 292))
        chest = smooth((y - 735) / 150) * smooth((1254 - y) / 162)
        curtain = smooth((abs(x - 630) - 217) / 232) * smooth((y - 559) / 414)
        anchor = smooth((1254 - y) / 245)
        rx = (
            x
            + (rx - x) * weight
            + chest * p["BodyAngleX"] * 1.9
            + curtain * anchor * 23 * p["HairSide"]
        )
        ry = (
            y
            + (ry - y) * weight
            - 12 * chest * p["Breath"]
            + curtain * anchor * 7 * p["HairSide"]
        )
    return emit(rx, ry, opacity)


def mesh(n, b, corner, index):
    l, t, r, d = np.array(b) / SCALE
    step = (
        22
        if n == "HeadBody"
        else (
            6 if n.startswith(("Lash", "Sclera", "Waterline", "Mouth", "Brow")) else 11
        )
    )
    nx, ny = max(5, int((r - l) / step)), max(5, int((d - t) / step))
    x, y = (
        v.ravel()
        for v in np.meshgrid(np.linspace(l, r, nx + 1), np.linspace(t, d, ny + 1))
    )
    uv = np.column_stack(
        ((corner[0] + (x - l) * SCALE) / SIZE, (corner[1] + (y - t) * SCALE) / SIZE)
    )
    tri = []
    for row in range(ny):
        for col in range(nx):
            a = row * (nx + 1) + col
            tri += [(a, a + nx + 1, a + 1), (a + 1, a + nx + 1, a + nx + 2)]
    keys = bindings(n)
    idx = [ids[k] for k in keys]
    forms, ops = [], []
    for values in product(*(params[i].keys for i in reversed(idx))):
        X, Y, opacity = pose(n, x, y, dict(zip(keys, values[::-1])))
        forms.append(np.column_stack((X / 500 - 1, Y / 500 - 1)).tolist())
        ops.append(opacity)
    return EmitMesh("Mesh" + n, index, 0, uv.tolist(), tri, idx, forms, ops)


def idle():
    curves = []
    for n, amp, freq, phase in [
        ("AngleX", 7, 1, 0),
        ("AngleY", 4, 2, 0.4),
        ("AngleZ", 5, 1, 1),
        ("BodyAngleX", 3, 1, -0.4),
        ("Breath", 0.48, 2, 0),
        ("HairFront", 0.29, 3, 0.1),
        ("HairSide", 0.46, 2, -0.7),
    ]:
        seg = [0, round(amp * sin(phase) + (0.5 if n == "Breath" else 0), 4)]
        for i in range(1, 49):
            seg.extend(
                [
                    0,
                    round(i / 6, 5),
                    round(
                        amp * sin(2 * pi * i / 48 * freq + phase)
                        + (0.5 if n == "Breath" else 0),
                        4,
                    ),
                ]
            )
        curves.append(dict(Target="Parameter", Id="Param" + n, Segments=seg))
    for c in "LR":
        curves.append(
            dict(
                Target="Parameter",
                Id="ParamEye" + c + "Open",
                Segments=[
                    0,
                    1,
                    0,
                    1.7,
                    1,
                    0,
                    1.79,
                    0,
                    0,
                    1.84,
                    0,
                    0,
                    1.96,
                    1,
                    0,
                    5.3,
                    1,
                    0,
                    5.4,
                    0,
                    0,
                    5.54,
                    1,
                    0,
                    8,
                    1,
                ],
            )
        )
    count = sum((len(c["Segments"]) - 2) // 3 for c in curves)
    dump(
        "Idle.motion3.json",
        dict(
            Version=3,
            Meta=dict(
                Duration=8,
                Fps=30,
                Loop=True,
                AreBeziersRestricted=True,
                CurveCount=len(curves),
                TotalSegmentCount=count,
                TotalPointCount=count + len(curves),
                UserDataCount=0,
                TotalUserDataSize=0,
            ),
            Curves=curves,
        ),
    )


def build():
    OUT.mkdir(exist_ok=True)
    data = list(layers())
    for c in "LR":
        item = next(row for row in data if row[0] == "Glimmer" + c)
        data.remove(item)
        data.insert(next(i for i, row in enumerate(data) if row[0] == "Lash" + c), item)
    placements = pack(data)
    meshes = [mesh(n, b, placements[n], i) for i, (n, b, _) in enumerate(data)]
    parts = [EmitPart("Part" + n, 300 + i) for i, (n, *_) in enumerate(data)]
    moc = build_moc3(
        dict(
            pixelsPerUnit=1000,
            originX=1000,
            originY=1000,
            width=2000,
            height=2000,
            flags=0,
        ),
        params,
        parts,
        meshes,
    )
    # Cubism draws each eye white into a mask shared by its iris and glint.
    ids_by_name = {n: i for i, (n, _, _) in enumerate(data)}
    refs = []
    for name, index in ids_by_name.items():
        if name.startswith(("Iris", "Glimmer")):
            meshes_section = moc.sections["artMeshes"]
            meshes_section["drawableMaskSourcesBeginIndices"][index] = len(refs)
            meshes_section["drawableMaskSourcesCounts"][index] = 1
            refs.append(ids_by_name["Sclera" + name[-1]])
    moc.counts["drawableMasks"] = len(refs)
    moc.sections["drawableMasks"]["artMeshSourcesIndices"] = refs
    (OUT / (NAME + ".moc3")).write_bytes(write_moc3(moc))
    expressions = []
    for name, values in dict(
        Starry=dict(
            Sparkle=0.8,
            Tere=0.46,
            MouthForm=0.7,
            EyeLOpen=1.16,
            EyeROpen=1.16,
            BrowLY=0.64,
            BrowRY=0.64,
        ),
        Smile=dict(
            MouthForm=0.96,
            Tere=0.65,
            EyeLSmile=1,
            EyeRSmile=1,
            EyeLOpen=0.76,
            EyeROpen=0.76,
        ),
        Think=dict(
            MouthForm=-0.33,
            EyeBallY=0.42,
            EyeBallX=-0.46,
            BrowLY=0.46,
            BrowRY=-0.24,
            BrowLAngle=0.6,
            BrowRAngle=0.26,
        ),
        Joy=dict(
            MouthForm=1,
            Tere=0.84,
            EyeLSmile=1,
            EyeRSmile=1,
            EyeLOpen=0,
            EyeROpen=0,
            BrowLY=0.32,
            BrowRY=0.32,
        ),
    ).items():
        file = name + ".exp3.json"
        dump(
            file,
            dict(
                Type="Live2D Expression",
                FadeInTime=0.18,
                FadeOutTime=0.25,
                Parameters=[
                    dict(
                        Id="Param" + k,
                        Value=v,
                        Blend="Multiply" if k.endswith("Open") else "Overwrite",
                    )
                    for k, v in values.items()
                ],
            ),
        )
        expressions.append(dict(Name=name, File=file))
    idle()
    dynamics = [
        PhysicsRig(
            id=part,
            driver_param="ParamAngleX",
            extra_drivers=["ParamAngleZ"],
            output_param="ParamHair" + part,
            mass=mass,
            length=length,
            drag=0.21,
        )
        for part, mass, length in [("Side", 1.2, 1.05), ("Front", 0.8, 0.62)]
    ]
    dump(NAME + ".physics3.json", physics3(SimpleNamespace(physics=dynamics)))
    refs = dict(
        Physics=NAME + ".physics3.json",
        Moc=NAME + ".moc3",
        Textures=["atlas.png"],
        Motions={"Idle": [dict(File="Idle.motion3.json")]},
        Expressions=expressions,
    )
    dump(
        NAME + ".model3.json",
        dict(
            Version=3,
            FileReferences=refs,
            Groups=[
                dict(
                    Target="Parameter",
                    Name="EyeBlink",
                    Ids=["ParamEyeLOpen", "ParamEyeROpen"],
                ),
                dict(Target="Parameter", Name="LipSync", Ids=["ParamMouthOpenY"]),
            ],
        ),
    )
    print(len(meshes), "meshes", len(params), "parameters", flush=True)
    psd = PSDImage.new("RGBA", (2000, 2000))
    for n, b, img in data:
        layer = psd.create_pixel_layer(img, name=n, top=b[1], left=b[0])
        layer.visible = n not in ("Blush", "MouthOpen") and (
            not n.startswith("Glimmer") or NAME == "GPTChan-Dragon"
        )
        if n.startswith(("Iris", "Glimmer")):
            layer.clipping = True
    psd.save("art/" + NAME + ".psd")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dragon", action="store_true", help="Build the four-pointed star pupil model")
    if parser.parse_args().dragon:
        NAME = "GPTChan-Dragon"
        OUT = Path(NAME)
    build()
