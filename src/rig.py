"""Build a native Cubism 3 bundle from named SVG groups on a 1000-unit stage."""

import argparse
from characters import NORMAL_VARIANTS, VARIANTS, choose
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
ORAL_LAYERS = ("MouthTeeth", "MouthTongue", "MouthFangs")
OPEN_LAYERS = ("MouthOpen", "MouthRim", *ORAL_LAYERS)
IRIS_LAYERS = ("Iris", "Glimmer", "Ice", "Petal", "Reflection")
EYE_LAYERS = ("Lash", "Sclera", "Waterline", "Brow", *IRIS_LAYERS)
CLASSIC = "GPTChan-Classic"
SPEECH_MODELS = ("GPTChan-Speech", "GPTChan-Stage", CLASSIC)
registration = {}
PROFILE = None
ROSE = False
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
    root = ET.parse(SOURCE.with_suffix(".svg")).getroot()
    defs = ET.tostring(root[0], encoding="unicode")
    for group in root[1:]:
        name = group.attrib["id"]
        if PROFILE or NAME == CLASSIC:
            # SVG matrices transform from the controls' coordinates into the
            # new portrait. Preserve their shear for the raised outer lashes.
            m = group[0].attrib["transform"].removeprefix("matrix(").removesuffix(")")
            sx, skew, _, sy, dx, dy = map(float, m.split())
            registration[name] = (sx, skew, sy, dx, dy)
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
    if name.startswith("Wing"):
        return ["BodyAngleX", "Breath"]
    if name == "Bodice":
        return ["BodyAngleX", "Breath", "BustX", "BustY"]
    use = ["AngleX", "AngleY", "AngleZ"]
    side = name[-1]
    if name.startswith(("Lash", "Waterline", "Sclera")):
        use += ["Eye" + side + "Open", "Eye" + side + "Smile"]
    elif name.startswith("Brow"):
        use += ["Brow" + side + "Y", "Brow" + side + "Angle"]
    elif name.startswith(IRIS_LAYERS):
        use += ["EyeBallX", "EyeBallY"]
        if name.startswith("Glimmer"):
            use += ["Sparkle"]
        elif name.startswith(("Ice", "Petal")):
            use += ["IrisTint"]
        elif name.startswith("Reflection"):
            use += ["CatchX", "CatchY"]
    if name.startswith(("Mouth", "Lip")):
        use += ["MouthOpenY", "MouthForm", "Round"]
    if name == "HeadBody":
        use += ["BodyAngleX", "Breath", "HairSide"]
    if name == "Drop":
        use += ["DropSwing" if NAME in ("GPTChan-Stage", CLASSIC) else "HairSide"]
    if name == "TopLock":
        use += ["HairFront"]
    if name == "Blush":
        use += ["Tere"]
    if name == "Scales":
        use += ["ScaleMark"]
    return use


def smooth(v):
    q = np.clip(v, 0, 1)
    return q * q * (3 - 2 * q)


def articulate(name, x, y, opening, form, rounding):
    """Keep enamel attached to the upper jaw and reveal it through the lips."""
    if name == "MouthLine":
        corner = np.minimum(((x - 639) / 22) ** 2, 1.0)
        width = (0.85 + 0.28 * form + 0.12 * opening) * (1 - 0.51 * rounding)
        lift = 4.0 if PROFILE else 8.0
        return 639 + (x - 639) * width, y - lift * form * corner, max(0, 1 - opening / 0.13)

    # The lip seal starts at y=722. U/O lower the corners and lift both
    # sides of the upper lip less than I. Teeth retain their own dimensions.
    scale = (0.79 + 0.2 * form + 0.15 * opening) * (1 - 0.65 * rounding)
    top = 722 - opening * (9 + 5 * rounding) + rounding
    bottom = 722 + opening * (27 + 5 * rounding) + rounding
    show = min(1.0, opening / 0.13)
    if name == "LipLight":
        return x, bottom + (y - 722), 1
    if name in ("MouthTeeth", "MouthFangs"):
        # The top teeth are obscured as the lips purse. The mask also
        # handles the tapered edges of the mouth during half-closures.
        x = 639 + (x - 639) * 0.87
        y = top + (y - 715) - 4 * rounding
        if name == "MouthFangs":
            # Reveal the tips gradually. Even in a narrow I they must
            # never reach the lower lip or stretch to follow the tongue.
            y -= max(0, 11 - 18 * opening)
        elif ROSE:
            y -= max(0, 3 - 4 * opening)
        show *= min(1.0, opening / 0.22) * (1 - rounding)
    elif name == "MouthTongue":
        x = 639 + (x - 639) * (0.94 - 0.21 * rounding)
        y = bottom + (y - 751) + 20 * (1 - opening) + 4 * rounding
        show *= min(1.0, opening / 0.5)
    else:
        x = 639 + (x - 639) * scale
        y = top + (y - 715) * max(0.02, (bottom - top) / 36)
    corner = np.minimum(((x - 639) / (34 * scale)) ** 2, 1)
    lift = (0.6 + 5 * form) if PROFILE else (3 + 7 * form)
    if ROSE:
        lift = .5 + 6 * form
    y -= (1 - rounding) * lift * corner
    # Shape an O without pinching the corners at the upper edge.
    if name in ("MouthOpen", "MouthRim"):
        y += 6 * rounding * opening * corner
    return x, y, show


def turn_face(name, x, y, tx, ty, yaw, pitch):
    """Extra local relief for the portrait. Keep horns, hair and neck anchored."""
    if name.startswith(EYE_LAYERS):
        # Rotate the whole socket. Project the moving star, iris and aperture
        # from the same frame so they remain registered right through a blink.
        side = -1 if name.endswith("R") else 1
        center = 637 + side * 120
        turn = 0.46 * yaw
        tx = tx + 46 * sin(turn) + (x - 637) * (cos(turn) - 1)
        tx -= 0.055 * max(0, side * yaw) * (x - center)
        ty += 0.046 * (x - 637) * yaw * pitch
    elif name.startswith(("Mouth", "Lip")):
        tx = tx + 34 * yaw + (x - 639) * (cos(0.46 * yaw) - 1)
        ty += 0.046 * (x - 639) * yaw * pitch
    elif name in ("HeadBody", "Blush", "Scales"):
        # The nose and jaw are painted into the base. Fade their extra depth
        # into the fringe above and the collar below, never moving the costume.
        relief = np.exp(-(((x - 637) / 206) ** 2))
        band = smooth((y - 424) / 220) * smooth((899 - y) / 155)
        tx += 39 * yaw * relief * band
        ty += 0.046 * (x - 637) * yaw * pitch * relief * band
    return tx, ty


def classic_projection(n, x, y, p, yaw, pitch, roll):
    """Project the smaller head around its own neck, leaving wings anchored."""
    if n == "TopLock":
        x = x + 23 * p["HairFront"] * smooth((115 - y) / 85)
    if n == "Drop":
        length = np.maximum(y - 492, 0)
        swing = .15 * p["DropSwing"] - .10 * roll
        x = x + sin(swing) * length
        y = y + (cos(swing) - 1) * length
    u, v = (x - 631) / 288, (y - 354) / 297
    depth = np.maximum(0, 1 - .95 * u * u - .86 * v * v)
    tx = x + yaw * (6 + 30 * depth) - u * yaw**2 * 6
    ty = y - pitch * (4 + 20 * depth) - v * pitch**2 * 4 + yaw * u * v * 3
    if n.startswith(EYE_LAYERS):
        side = -1 if n.endswith("R") else 1
        tx += 13 * yaw + (x - 631) * (cos(.42 * yaw) - 1)
        tx -= .047 * max(0, side * yaw) * (x - 631 - side * 73)
    elif n.startswith(("Mouth", "Lip")):
        tx += 22 * yaw + (x - 634) * (cos(.42 * yaw) - 1)
    else:
        dome = np.exp(-(((x - 633) / 132) ** 2))
        tx += 24 * yaw * dome * smooth((y - 328) / 115) * smooth((608 - y) / 90)
    a = -roll * .139
    rx = 632 + (tx - 632) * cos(a) - (ty - 492) * sin(a)
    ry = 492 + (tx - 632) * sin(a) + (ty - 492) * cos(a)
    if n == "HeadBody":
        # The neckline sits just under the jaw. Let lateral hair follow the
        # head longer than the neck, and keep breathing clear of the wings.
        side = smooth((abs(x - 632) - 105) / 93)
        falloff = smooth((abs(x - 632) - 221) / 194)
        head = 1 - smooth((y - 504 + 76 * falloff) / (117 + 147 * side))
        chest = smooth((y - 562) / 140) * smooth((1200 - y) / 270)
        drift = falloff * smooth((y - 494) / 355) * smooth((1100 - y) / 205)
        rx = x + head * (rx - x) + 1.6 * chest * p["BodyAngleX"] + 19 * drift * p["HairSide"]
        ry = y + head * (ry - y) - 9 * chest * p["Breath"] + 5 * drift * p["HairSide"]
    return -13 + .816 * rx, 17 + .816 * ry


def portrait_projection(n, x, y, p, yaw, pitch, roll):
    """A registered face dome with an anchored costume and an independent tassel."""
    cx, cy, scale = PROFILE["frame"]
    w = PROFILE["hairWidth"]
    eye_l, eye_r = PROFILE["eyes"]
    center = (eye_l[0] + eye_r[0]) * .5
    eye = (eye_l[1] + eye_r[1]) * .5
    chin = PROFILE["chin"]
    if n == "TopLock":
        root = PROFILE["lockRoot"]
        x = x + w * .069 * p["HairFront"] * smooth((root-y)/(root*.82))
    if n == "Drop":
        hinge, root, tip = PROFILE["tassel"]
        radius = (y - root).clip(0, tip-root)
        theta = .142 * p["DropSwing"] - .091 * roll
        delta = (x - hinge) * smooth(radius/(.34*(tip-root)))
        x = x + sin(theta)*radius + (cos(theta)-1)*delta
        y = y + (cos(theta)-1)*radius - sin(theta)*delta

    u, v = (x-center)/w, (y-eye*.86)/(chin*.54)
    depth = np.maximum(0, 1 - .92*u*u - .85*v*v)
    tx = x + yaw*w*(.022 + .102*depth) - u*yaw*yaw*w*.022
    ty = y - pitch*w*(.014 + .064*depth) - v*pitch*pitch*w*.012 + yaw*u*v*w*.009
    if n.startswith(EYE_LAYERS):
        side = -1 if n.endswith("R") else 1
        pivot = eye_l[0] if side < 0 else eye_r[0]
        tx += w*.034*yaw + (x-center)*(cos(.40*yaw)-1)
        tx -= .043*max(0,side*yaw)*(x-pivot)
    elif n.startswith(("Mouth","Lip")):
        tx += w*.065*yaw + (x-PROFILE["mouth"][0])*(cos(.42*yaw)-1)
    else:
        relief = np.exp(-((x-center)/(.48*w))**2)
        tx += w*.078*yaw*relief*smooth((y-eye*.74)/(.34*eye))*smooth((chin+54-y)/(.3*w))

    a = -roll*.115
    pivot_y = chin - .178*w
    rx = center + (tx-center)*cos(a) - (ty-pivot_y)*sin(a)
    ry = pivot_y + (tx-center)*sin(a) + (ty-pivot_y)*cos(a)
    if n == "HeadBody":
        # Let the back curls follow down to the shoulder; keep the book still.
        outer = smooth((abs(x-center)-w*.47)/(.51*w))
        stop = chin + 72 + outer*(PROFILE["tassel"][2]-chin+98)
        neck = chin - .12*w - .19*w*outer
        head = 1-smooth((y-neck)/(stop-neck))
        torso = smooth((y-chin)/110)*smooth((1210-y)/240)
        sway = outer*smooth((y-chin*.81)/(w*.78))*smooth((1200-y)/150)
        rx = x+(rx-x)*head+1.35*torso*p["BodyAngleX"]+22*sway*p["HairSide"]
        ry = y+(ry-y)*head-8*torso*p["Breath"]+4*sway*p["HairSide"]
    return cx + scale*rx, cy + scale*ry


def bodice(x, y, p):
    """Spring displacement in garment space, with a fixed neckline and waist."""
    if PROFILE:
        # Constrain travel above the book and inside the two foreground curls.
        torso = smooth((y - PROFILE["chin"]) / 110) * smooth((1210 - y) / 240)
        band = smooth((y - 621) / 87) * smooth((797 - y) / 47)
        w = band * smooth((x - 468) / 82) * smooth((798 - x) / 68)
        # The brooch and upper bow are secured at the neck.
        w *= 1 - .73 * np.exp(-((x - 639) / 84) ** 2) * smooth((769 - y) / 68)
        dx, dy = 1.35 * torso * p["BodyAngleX"], -8 * torso * p["Breath"]
        ox, oy, s = PROFILE["frame"]
        travel = 12.6
    else:
        torso = smooth((y - 562) / 140) * smooth((1200 - y) / 270)
        band = smooth((y - 725) / 124) * smooth((1042 - y) / 93)
        w = band * smooth((x - 418) / 72) * smooth((839 - x) / 73)
        # The narrow centre seam stretches less than the fabric on either side.
        w *= 1 - .24 * np.exp(-((x - 632) / 39) ** 2)
        if ROSE:
            # Keep the hanging crystal attached to its chain above the neckline.
            w *= 1 - np.exp(-((x - 634) / 40) ** 4) * smooth((867 - y) / 42)
        dx, dy = 1.6 * torso * p["BodyAngleX"], -9 * torso * p["Breath"]
        ox, oy, s = -13, 17, .816
        # Classic and Rose share 70% of the original excursion on both axes.
        # Scale the mesh once so Cubism physics and offline playback agree.
        travel = 17.8 * .70
    side = np.tanh((x - 632) / 100)
    dx += w * travel * (.62 * p["BustX"] + .09 * side * p["BustY"])
    dy += w * travel * (p["BustY"] + .20 * side * p["BustX"])
    return ox + s * (x + dx), oy + s * (y + dy), 1.


def pose(n, x, y, p):
    if PROFILE or NAME == CLASSIC:
        sx, skew, sy, dx, dy0 = registration[n]
        cx, cy, scale = PROFILE["frame"] if PROFILE else (-13,17,.816)
        x = ((x - cx) / scale - dx) / sx
        y = ((y - cy) / scale - dy0 - skew * x) / sy
        if n == "Bodice":
            return bodice(x, y, p)
        if n.startswith("Wing"):
            # The hidden root follows the shoulder. Lift the outer span on
            # inhalation, and foreshorten the far wing on a turn.
            side = 1 if n == "WingL" else -1
            span = smooth((side * (x - 627) - 230) / 365)
            turn, air = p["BodyAngleX"], p["Breath"]
            x += (1.6 - 2.4 * span) * turn + side * 9 * span * (air - .5)
            y -= 9 * air + span * (36 * (air - .5) + side * turn)
            return cx + scale * x, cy + scale * y, 1.
    else:
        x, y = (x - 19.72) / 0.766, (y - 39.44) / 0.766

    def emit(X, Y, opacity=1):
        return 19.72 + 0.766 * X, 39.44 + 0.766 * Y, opacity

    yaw, pitch, roll = [p["Angle" + axis] / 30 for axis in "XYZ"]
    opacity = 1.0
    side = n[-1]
    # Use mirrored local coordinates for anatomically symmetric lids.
    if n.startswith(EYE_LAYERS):
        u = x if side == "R" else 1274 - x
        dy = 0 if side == "R" else -2
        v = y - dy
        if n.startswith("Brow"):
            y = (
                y
                - 20 * p["Brow" + side + "Y"]
                - (u - 499) * 0.29 * p["Brow" + side + "Angle"]
            )
        elif n.startswith(IRIS_LAYERS):
            if n.startswith("Ice"):
                opacity = max(0, -p["IrisTint"])
            elif n.startswith("Petal"):
                opacity = max(0, p["IrisTint"])
            elif n.startswith("Reflection"):
                x = x + 4.5 * p["CatchX"]
                y = y + 3.0 * p["CatchY"]
            elif n.startswith("Glimmer") and NAME != "GPTChan":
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
    elif n.startswith(("Mouth", "Lip")) and NAME in SPEECH_MODELS:
        x, y, opacity = articulate(n, x, y, p["MouthOpenY"], p["MouthForm"], p["Round"])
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
    elif n == "Scales":
        opacity = p["ScaleMark"]
    elif n == "TopLock" and NAME != CLASSIC and not PROFILE:
        x = x + 35 * p["HairFront"] * smooth((141 - y) / 133)
    elif n == "Drop" and NAME != CLASSIC and not PROFILE:
        if "DropSwing" in p:
            # A rigid pendant rotating about the hook, with a fixed root.
            radius = (y - 665).clip(0)
            theta = p["DropSwing"] * 0.14 - 0.10 * roll
            x = x + sin(theta) * radius
            y = y + (cos(theta) - 1) * radius
        else:
            x = x + (0.15 * p["HairSide"] - 0.1 * roll) * (y - 658).clip(0)
    if PROFILE or NAME == CLASSIC:
        project = portrait_projection if PROFILE else classic_projection
        X, Y = project(n, sx*x + dx, sy*y + skew*x + dy0, p, yaw, pitch, roll)
        return X, Y, opacity
    # Face dome and skull share the same projected surface at all layer boundaries.
    u, v = (x - 631) / 411, (y - 500) / 451
    depth = np.maximum(0, 1 - 0.92 * u * u - 0.85 * v * v)
    tx = x + yaw * (9 + 51 * depth) - u * yaw * yaw * 12
    ty = y - pitch * (6 + 31 * depth) - v * pitch * pitch * 7 + yaw * u * v * 6
    if NAME in SPEECH_MODELS:
        tx, ty = turn_face(n, x, y, tx, ty, yaw, pitch)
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
    left, top, right, bottom = np.array(b) / SCALE
    step = (
        22
        if n == "HeadBody"
        else (
            6 if n.startswith(("Lash", "Sclera", "Waterline", "Mouth", "Brow")) else 11
        )
    )
    nx = max(5, int((right - left) / step))
    ny = max(5, int((bottom - top) / step))
    x, y = (
        v.ravel()
        for v in np.meshgrid(np.linspace(left, right, nx + 1), np.linspace(top, bottom, ny + 1))
    )
    uv = np.column_stack(
        ((corner[0] + (x - left) * SCALE) / SIZE, (corner[1] + (y - top) * SCALE) / SIZE)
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
    OUT.mkdir(parents=True, exist_ok=True)
    data = list(layers())
    for c in "LR":
        for layer in ("Glimmer", "Reflection"):
            item = next((row for row in data if row[0] == layer + c), None)
            if item:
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
    # Cubism reuses each aperture for all layers visible through it.
    ids_by_name = {n: i for i, (n, _, _) in enumerate(data)}
    refs = []
    for name, index in ids_by_name.items():
        if name.startswith(IRIS_LAYERS):
            source = "Sclera" + name[-1]
        elif name in ORAL_LAYERS:
            source = "MouthOpen"
        else:
            continue
        meshes_section = moc.sections["artMeshes"]
        meshes_section["drawableMaskSourcesBeginIndices"][index] = len(refs)
        meshes_section["drawableMaskSourcesCounts"][index] = 1
        refs.append(ids_by_name[source])
    moc.counts["drawableMasks"] = len(refs)
    moc.sections["drawableMasks"]["artMeshSourcesIndices"] = refs
    (OUT / (FILE_ID + ".moc3")).write_bytes(write_moc3(moc))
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
    if "BustY" in ids:
        # Cubism runtimes use these pendulums. The offline renderer samples
        # the matching garment controls directly after its voice-driven pass.
        dynamics.extend([
            PhysicsRig(id="BustX", driver_param="ParamBodyAngleX",
                       extra_drivers=["ParamAngleZ"], output_param="ParamBustX",
                       mass=.94, length=.60, drag=.27),
            PhysicsRig(id="BustY", driver_param="ParamAngleY", pitch_angle=True,
                       output_param="ParamBustY", mass=.85, length=.53, drag=.24),
        ])
    dump(FILE_ID + ".physics3.json", physics3(SimpleNamespace(physics=dynamics)))
    refs = dict(
        Physics=FILE_ID + ".physics3.json",
        Moc=FILE_ID + ".moc3",
        Textures=["atlas.png"],
        Motions={"Idle": [dict(File="Idle.motion3.json")]},
        Expressions=expressions,
    )
    dump(
        FILE_ID + ".model3.json",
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
        layer.visible = (
            n not in ("Blush", "Scales", *OPEN_LAYERS)
            and not n.startswith(("Ice", "Petal"))
            and (not n.startswith("Glimmer") or NAME != "GPTChan")
        )
        if n.startswith(IRIS_LAYERS) or n in ORAL_LAYERS:
            layer.clipping = True
    psd.save(SOURCE.with_suffix(".psd"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--dragon", action="store_true", help="Build the four-pointed star pupil model")
    variant.add_argument("--speech", action="store_true", help="Build a separate star pupil model with a layered mouth")
    variant.add_argument("--stage", action="store_true", help="Build the adjustable narration rig")
    variant.add_argument("--classic", action="store_true", help="Build the longer-proportioned dragon portrait")
    parser.add_argument("--character", help="Character ID (default: gpt)")
    variant.add_argument("--variant", choices=VARIANTS)
    args = parser.parse_args()
    actor = None
    if args.character and (args.dragon or args.speech):
        parser.error("Legacy GPT models have no --character")
    if args.character or args.variant or args.classic or args.stage:
        style = args.variant or ("chibi" if args.stage else "normal")
        actor = choose(parser, args.character or "gpt", style)
        ROSE = style == "rose"
        args.stage, args.classic = style == "chibi", style in NORMAL_VARIANTS
        spec = actor.art / "rig.json"
        if spec.exists():
            PROFILE = json.loads(spec.read_text())
            if PROFILE["style"] != "amber":
                parser.error(f"Unknown face style in {spec}")
    if args.speech or args.stage or args.classic:
        NAME = CLASSIC if args.classic else "GPTChan-Stage" if args.stage else "GPTChan-Speech"
        OUT = actor.model if actor else Path("characters/gpt/legacy") / NAME
        params[ids["MouthOpenY"]] = param("MouthOpenY", [0, 0.13, 0.26, 0.5, 1])
        params[ids["Round"]] = param("Round", [0, 0.72, 1])
        if args.stage or args.classic:
            colors = () if PROFILE else ("IrisTint", "ScaleMark")
            garment = ("BustX", "BustY") if args.classic else ()
            for extra in (*colors, "CatchX", "CatchY", "DropSwing", *garment):
                ids[extra] = len(params)
                params.append(param(extra, [0, 1] if extra == "ScaleMark" else [-1, 0, 1]))
    elif args.dragon:
        NAME = "GPTChan-Dragon"
    if not actor:
        OUT = Path("characters/gpt/legacy") / NAME
    SOURCE = actor.art / "layers" if actor else Path("art") / NAME
    FILE_ID = actor.model_id if actor else NAME
    build()
