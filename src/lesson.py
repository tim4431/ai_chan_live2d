"""Motion graphics for a Mandarin micro-lesson on atmospheric scintillation."""

from math import cos, sin, pi
import json, random
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

gold = "#ffce69"
cream = "#fff5dd"
mint = "#79efdc"
sky = "#9ec3df"
dark = "#18203b"


@lru_cache(None)
def font(size, latin=False):
    if latin:
        return ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", size
        )
    return ImageFont.truetype(
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", size, index=2
    )


def label(d, xy, text, size, color=cream, anchor="lm", latin=False):
    d.text(xy, text, font=font(size, latin), fill=color, anchor=anchor)


def dot(d, x, y, r, c):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def spark(d, x, y, r, c):
    d.polygon(
        [
            (x + r * cos(a) * s, y + r * 1.24 * sin(a) * s)
            for a, s in [(i * pi / 4, 0.33 if i % 2 else 1) for i in range(8)]
        ],
        fill=c,
    )


def orbit(d, x, y, r, h, tilt, color, width):
    points = []
    for i in range(201):
        t = i * pi / 100
        points.append(
            (
                x + cos(t) * r * cos(tilt) - sin(t) * h * sin(tilt),
                y + sin(t) * h * cos(tilt) + cos(t) * r * sin(tilt),
            )
        )
    d.line(points, color, width, joint="curve")


@lru_cache(None)
def halo(radius, color):
    img = Image.new("RGBA", (radius * 2, radius * 2))
    d = ImageDraw.Draw(img)
    for i in range(radius, 0, -1):
        dot(d, radius, radius, i, color + (round(194 * (1 - i / radius) ** 2),))
    return img


def glow(img, x, y, r, col=(255, 168, 63)):
    img.alpha_composite(halo(r, col), (int(x - r), int(y - r)))


def base(presenter="GPT 娘"):
    rng = random.Random(43)
    y, x = np.mgrid[:1080, :1920]
    a = np.exp(-(((x - 1480) / 740) ** 2) - ((y - 520) / 690) ** 2)
    b = np.exp(-(((x - 210) / 980) ** 2) - ((y - 1140) / 660) ** 2)
    rgb = np.stack(
        [18 + 16 * a + 24 * b, 23 + 66 * a + 30 * b, 53 + 55 * a + 61 * b], axis=-1
    )
    rgb += np.random.default_rng(19).normal(0, 1.25, (1080, 1920, 1))
    img = Image.fromarray(rgb.astype("uint8")).convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(475):
        x, y = rng.randrange(1920), rng.randrange(1080)
        dot(
            d,
            x,
            y,
            rng.choice([0.5, 1, 1, 1, 1.7, 2.2]),
            rng.choice(["#7f99c2", "#46658b", "#526894", "#6377a4"]),
        )
    for i in range(3):
        orbit(
            d,
            1462,
            574,
            579 + i * 30,
            491 + i * 21,
            -1.14,
            "#3b6381",
            2 if i == 1 else 1,
        )
    for j in range(2):
        points = [
            (
                x,
                1080
                - 115 * j
                - 48 * sin(x / 208 + j * 3)
                - 18 * sin(x / 101)
                + 13 * sin(x / 34),
            )
            for x in range(0, 1921, 5)
        ]
        d.polygon(
            [(0, 1080)] + points + [(1920, 1080)], fill=["#232954", "#192342"][1 - j]
        )
    for x, y, r, c in [
        (918, 290, 12, mint),
        (1860, 127, 20, gold),
        (751, 135, 11, cream),
        (947, 768, 14, cream),
        (81, 708, 9, mint),
        (1040, 168, 12, gold),
    ]:
        spark(d, x, y, r, c)
    # Observatory mark
    dot(d, 130, 108, 27, gold)
    orbit(d, 130, 108, 45, 10, -0.45, cream, 4)
    # Keep the chapter label clear of the decorative star at x=751.
    name = " ".join(presenter.split())[:64]
    title = name + "小课堂"
    size = 38
    while size > 26 and font(size).getlength(title) > 390:
        size -= 1
    while font(size).getlength(title) > 390:
        name = name[:-1]
        title = name + "…小课堂"
    divider = 193 + round(font(size).getlength(title)) + 37
    label(d, (193, 106), title, size)
    d.line((divider, 91, divider, 126), "#7086ac", 2)
    label(d, (divider + 29, 109), "观星篇", 28, mint)
    return img


def opening(img, d, t, end=False):
    x = 110
    label(d, (x, 333), "星星为什么" if not end else "星光在闪", 121)
    label(d, (x, 505), "会眨眼？" if not end else "大气在动", 145, gold)
    d.arc((123, 627, 669, 696), 182, 346, fill=mint, width=7)
    star_x, star_y = 591, 771 + 15 * sin(t * 2)
    orbit(d, 492, 781, 331, 56, -0.19, "#7fa3d1", 2)
    orbit(d, 492, 781, 277, 85, 0.09, "#536897", 2)
    for i in range(3):
        phase = t * 1.8 + i * 2.1
        dot(
            d,
            492 + 325 * cos(phase) + 10 * sin(phase),
            781 - 62 * cos(phase) + 55 * sin(phase),
            6 + i * 2,
            [cream, mint, gold][i],
        )
    glow(img, star_x, star_y, 133)
    spark(d, star_x, star_y, 51 + 14 * sin(t * 5.1), gold)
    spark(d, star_x, star_y, 27 + 7 * sin(t * 5.1), cream)
    spark(d, star_x + 65, star_y - 62, 14 + 3 * cos(t * 5), mint)


def lamp(img, d, t):
    label(d, (110, 277), "隔着热气看灯", 86)
    x = 775
    y = 548
    d.line((x, 579, x, 816), sky, 13)
    d.line((x + 5, 579, x + 5, 816), dark, 5)
    d.rounded_rectangle((736, 799, 814, 822), 9, fill=sky)
    dx = 6 * sin(t * 14) + 5 * cos(t * 12)
    glow(img, x + dx, y, 156)
    dot(d, x + dx, y, 59, gold)
    dot(d, x + dx, y, 43, cream)
    d.polygon(
        [(x - 78, 532), (x - 29, 474), (x + 29, 474), (x + 78, 532)], fill="#4d7298"
    )
    d.line((x - 76, 532, x + 76, 532), mint, 7)
    dot(d, x, 472, 9, mint)
    for i in range(4):
        path = [
            (382 + i * 61 + 15 * sin(k / 27 - 3 * t + i), 691 - k) for k in range(254)
        ]
        d.line(path, "#6696b7", 12)
        d.line(path, mint, 4)
    d.rounded_rectangle((361, 715, 608, 797), radius=41, fill="#394870")
    for x in range(395, 600, 43):
        d.rounded_rectangle((x, 741, x + 19, 771), 8, fill="#ff9464")
    d.line(
        [
            (780 - i, 551 + 8 * sin(i / 69 + t * 11) * sin(i * pi / 557))
            for i in range(559)
        ],
        gold,
        4,
    )
    eye(d, 217, 552)
    label(d, (487, 841), "热气", 33, mint, "mm")
    label(d, (773, 856), "灯", 33, cream, "mm")


def eye(d, x, y):
    pts = [
        (x + i, y + sign * 47 * cos(pi * i / 160))
        for sign in [-1, 1]
        for i in range(-80 * (-sign), 81 * (-sign), -sign * 2)
    ]
    d.polygon(pts, fill=cream)
    dot(d, x, y, 39, mint)
    dot(d, x, y, 27, dark)
    dot(d, x - 12, y - 10, 10, cream)


def refraction(img, d, t, step):
    label(d, (110, 273), ["流动的大气", "光线改变方向", "亮度时强时弱"][step], 83)
    for i in range(4):
        path = [
            (
                x,
                490
                + 62 * i
                + 14 * sin(x / 63 + 1.6 * t + 2 * i)
                + 10 * cos(x / 128 - t),
            )
            for x in range(116, 911, 2)
        ]
        lower = [
            (
                x,
                552
                + 62 * i
                + 14 * sin(x / 63 + 1.6 * t + 2 * i + 2)
                + 10 * cos(x / 128 - t),
            )
            for x in range(116, 911, 2)
        ]
        d.polygon(
            path + lower[::-1], fill=["#28406a", "#2c5782", "#296784", "#257c8e"][i]
        )
        d.line(path, "#70c7ce", 2)
        for j in range(4):
            x = 240 + (156 * j + t * 44 + i * 27) % 620
            y = 523 + 62 * i + 10 * cos(x / 128 - t)
            d.line((x, y, x + 31, y), "#4a88a3", 4)
            d.line([(x + 24, y - 6), (x + 31, y), (x + 24, y + 6)], "#4a88a3", 3)
    label(d, (165, 615), "大气", 31, cream)
    glow(img, 253, 405, 88)
    spark(d, 253, 405, 35, gold)
    spark(d, 253, 405, 17, cream)
    eye(d, 791, 841)
    for i in range(3):
        phase = t * 3
        pts = [
            (253, 405),
            (362 + i * 13, 490),
            (447 + 22 * sin(phase + i) + i * 14, 548),
            (530 + 44 * sin(phase + i / 2), 616),
            (625 + 39 * sin(phase + i / 3), 690),
            (680 + 29 * cos(phase) + i * 17, 733),
            (791 + 75 * sin(phase + i / 4) + 33 * (i - 1), 841),
        ]
        col = [gold, cream, gold][i]
        d.line(pts, col, 5 if i == 1 else 3, joint="curve")
        q = (t * 3 + i * 2) % 6
        j = int(q)
        x, y = [a + (b - a) * (q - j) for a, b in zip(pts[j], pts[j + 1])]
        dot(d, x, y, 7, cream)
    if step == 2:
        glow(img, 791, 841, round(150 - 95 * abs(sin(phase + 0.25))))
        label(d, (140, 828), "进入眼睛的光", 33, mint)
        for j in range(7):
            d.rounded_rectangle(
                (382 + j * 29, 843 - j * 5, 401 + j * 29, 850),
                3,
                fill=gold if j < 7 - 6 * abs(sin(phase + 0.25)) else "#53618a",
            )


class Lesson:
    def __init__(self, presenter="GPT 娘"):
        self.background = base(presenter)
        self.cues = json.loads(Path("art/story.json").read_text())

    def compose(self, portrait, t):
        img = self.background.copy()
        d = ImageDraw.Draw(img)
        k = sum(t >= a - 0.15 for a, _, _ in self.cues[1:])
        if k in [0, 6]:
            opening(img, d, t, k == 6)
        elif k < 3:
            lamp(img, d, t)
        else:
            refraction(img, d, t, k - 3)
        img.alpha_composite(portrait, (839, 0))
        a, b, line = self.cues[k]
        if a - 0.15 <= t <= b + 0.14:
            width = font(46).getlength(line) / 2 + 46
            d.rounded_rectangle(
                (960 - width, 939, 960 + width, 1031), radius=30, fill="#0d1534"
            )
            label(d, (960, 981), line, 46, "#fffaf2", "mm")
        return img


class Portrait:
    """Standalone square MP4 for a new narration, with optional line-timed captions."""

    def __init__(self, cues=None):
        self.background = base().crop((840, 0, 1920, 1080))
        self.cues = json.loads(cues.read_text()) if cues else []

    def compose(self, portrait, t):
        img = self.background.copy()
        img.alpha_composite(portrait)
        for a, b, text in self.cues:
            if a - 0.14 <= t <= b + 0.12:
                d = ImageDraw.Draw(img)
                size = 42
                while size > 15 and font(size).getlength(text) > 982:
                    size -= 1
                d.text(
                    (540, 992),
                    text,
                    font=font(size),
                    fill=cream,
                    anchor="mm",
                    stroke_fill=dark,
                    stroke_width=5,
                )
                break
        return img
