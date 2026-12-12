"""Draw one native RGB frame at cycle phase t in [0, 1)."""

from math import cos, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from .merry_christmas import merry_christmas
from .nativity import nativity

SIZE = (96, 16)


def sky(top, bottom):
    rgb = np.linspace(top, bottom, 16, dtype=np.uint8)
    return Image.fromarray(np.repeat(rgb[:, None, :], 96, axis=1))


def moon(d, x, y):
    d.ellipse((x - 2, y - 2, x + 2, y + 2), "#ffedbd")


def cityscape(t):
    im = sky((22, 12, 55), (192, 51, 114))
    d = ImageDraw.Draw(im)
    rng = Random(31)
    moon(d, 65, 3)
    for x in range(0, 96, 4):
        y = rng.randrange(6, 11)
        d.rectangle((x, y, x + 3, 13), "#422058")
        d.point((x + 1, y + 1), "#ff8859")
    for x, y, w in [
        (0, 4, 9),
        (11, 1, 7),
        (21, 7, 11),
        (46, 3, 9),
        (73, 6, 7),
        (83, 2, 13),
    ]:
        d.rectangle((x, y, x + w, 13), "#100e2a")
        for a in range(x + 1, x + w, 3):
            for b in range(y + 1, 12, 2):
                d.line((a, b, a + 1, b), rng.choice(["#34bcdf", "#ffac50", "#331d49"]))
    # Pagoda with three swept eaves
    d.rectangle((37, 4, 41, 13), "#250f29")
    d.line((39, 0, 39, 6), "#100e24")
    d.point((39, 0), "#ffc248")
    for y, w in [(5, 4), (8, 5), (11, 6)]:
        d.line((37, y + 1, 41, y + 1), "#ff6635")
        d.polygon([(39, y - 2), (39 + w, y), (39 - w, y)], "#090921")
        for s in [-1, 1]:
            d.line((39 + s * w, y - 1, 39 + s * (w - 2), y), "#08051a")
            d.point((39 + s * (w - 1), y + 1), "#ffb33e")
    for x, y, c in [(8, 5, "#ff2975"), (53, 4, "#00f9ec"), (81, 3, "#ff4355")]:
        d.rectangle((x, y, x + 4, y + 7), c)
        d.line((x + 1, y + 2, x + 3, y + 2), "#241138")
        d.line((x + 2, y + 1, x + 2, y + 4), "#241138")
        d.line((x + 1, y + 5, x + 3, y + 5), "#241138")
    d.rectangle((0, 13, 95, 15), "#130d2b")
    for x, c in [(10, "#ec287b"), (39, "#ff6622"), (55, "#11cccc"), (83, "#ed3656")]:
        for y in [14, 15]:
            a = x + round(2 * sin(t * tau * 2 + y * 3 + x))
            d.line((a - 2, y, a + 2, y), c)
    for _ in range(41):
        y = (rng.randrange(16) + round(t * 48)) % 16
        x = (rng.randrange(96) - y // 4) % 96
        d.point((x, y), "#81a9eb")
        d.point((x, y - 1), "#495d9c")
    return im


def aquarium(t):
    im = sky((3, 69, 99), (2, 6, 33))
    d = ImageDraw.Draw(im)
    for x in range(96):
        d.point((x, round(0.6 + 0.6 * sin(x * 0.45 + t * tau * 2))), "#11adc0")
        d.line((x, 14 + (x * x % 7) % 2, x, 15), "#91654c" if x % 3 else "#f2b565")
    for x in [3, 7, 30, 56, 59, 88, 93]:
        for j in range(3 + x % 7):
            a = x + round(sin(j * 0.7 + x + tau * t) * j / 5)
            d.point((a, 14 - j), "#18cb87")
            d.point((a + 1, 14 - j), "#087964")
    for i in range(12):
        y = (i * 7 - int(t * 16)) % 16
        d.point((12 + i % 3 * 32 + round(sin(i + y)), y), "#84faff")
    for start, y, s, c in [
        (4, 5, 1, "#ff7333"),
        (46, 10, -1, "#ffcf29"),
        (72, 5, 1, "#ed459e"),
    ]:
        x = (start + round(s * t * 96)) % 96
        y += round(sin(t * tau * 2 + start))
        for a in (x - 96, x, x + 96):
            for j, row in enumerate(
                ["...ccc..", "..cwcwc.", "tccwcwck", "..cwcwc.", "...ccc.."]
            ):
                for k, p in enumerate(row):
                    if p != ".":
                        d.point(
                            (a + s * k, y + j - 2),
                            {"c": c, "w": "ivory", "k": "black", "t": c}[p],
                        )
            for v in [-1, 1]:
                d.line((a, y, a - s * (1 + int(sin(t * tau * 5) > 0)), y + v), c)
    return im


def aurora(t):
    y, x = np.indices((16, 96))
    a = t * tau
    ridge = 6 + 2 * np.sin(0.115 * x + a) + 1.3 * np.cos(0.19 * x - a)
    glow = np.exp(-abs(y - ridge) * np.where(y > ridge, 1.35, 0.34)) * (
        0.75 + 0.23 * np.sin(x * 0.8 + a * 2)
    )
    im = Image.fromarray(
        np.stack(
            [
                7 + glow * (80 + 74 * np.cos(x * 0.09 + a)),
                10 + glow * (178 - 76 * np.cos(x * 0.09 + a)),
                40 + glow * 142,
            ],
            axis=-1,
        ).astype("uint8")
    )
    d = ImageDraw.Draw(im)
    for i in range(20):
        d.point((i * 37 % 96, i * i % 5), "#bfefff")
    for x in range(96):
        h = 11 + round(1.4 * sin(0.24 * x) + sin(0.51 * x))
        d.line((x, h, x, 15), "#101334")
        if h < 11:
            d.point((x, h), "#87aacb")
    for x in [0, 4, 9, 14, 34, 69, 75, 87, 91, 95]:
        d.polygon([(x - 3, 15), (x, 7 + x % 6), (x + 3, 15)], "#010512")
    return im


def train(t):
    im = sky((89, 48, 151), (255, 155, 57))
    d = ImageDraw.Draw(im)
    moon(d, 70, 3)
    for x in range(96):
        d.line((x, round(8 + 2 * sin(x * 0.21) + sin(x * 0.6)), x, 15), "#412457")
    d.line((0, 14, 95, 14), "#ff945f")
    for x in range(0, 96, 5):
        d.line((x, 15, x + 1, 15), "#965277")
    for x in [10, 53, 89]:
        d.line((x, 1, x, 13), "#241536")
    d.line((0, 1, 95, 1), "#241536")
    for base in [round(t * 96) - 96, round(t * 96)]:
        for j in range(3):
            x = base + j * 22
            d.rounded_rectangle((x, 6, x + 20, 12), radius=2, fill="#ffeaca")
            d.line((x, 10, x + 20, 10), "#e02c31")
            for k in [2, 6, 10, 14, 18]:
                d.rectangle(
                    (x + k, 7, x + k + 1, 8), "#17314e" if k != 10 else "#ff9825"
                )
            for k in (3, 16):
                d.line((x + k, 13, x + k + 2, 13), "black")
        d.polygon([(x + 20, 6), (x + 26, 11), (x + 26, 12), (x + 19, 12)], "#fff1cf")
        d.line((x + 20, 7, x + 23, 9), "#132336", 2)
        d.line((x + 25, 11, x + 27, 11), "#ffff72")
        d.line((base, 11, base + 1, 11), "red")
        d.line((base + 26, 11, base + 30, 11), "#ffe881")
        d.line((base + 29, 12, base + 32, 12), "#ff934a")
    return im


def fireplace(t):
    im = Image.new("RGB", SIZE, "#130611")
    d = ImageDraw.Draw(im)
    for y in range(0, 16, 4):
        for x in range(-6 if y % 8 else 0, 96, 12):
            d.rectangle((x, y, x + 10, y + 2), "#69221c")
            d.line((x, y, x + 9, y), "#a23c21")
    d.rounded_rectangle((14, 1, 81, 16), radius=5, fill="#210909", outline="#f06b22")
    for x in range(17, 79):
        a = t * tau
        h = (
            7
            + 3 * sin(x * 0.53 + a * 2)
            + 2 * sin(x * 0.96 - a * 3)
            + sin(x * 2 + a * 5)
        ) * min(1, (x - 16) / 6, (79 - x) / 6)
        for scale, c in [
            (1, "#d72b08"),
            (0.73, "#ff7810"),
            (0.46, "#ffca23"),
            (0.22, "#fff898"),
        ]:
            d.line((x, 13, x, 13 - round(h * scale)), c)
    for x in [17, 38, 59]:
        d.rounded_rectangle((x, 12, x + 19, 15), 1, "#491119")
        for j in range(1, 19):
            d.point(
                (x + j, 13 + j % 2),
                "#ff4c13" if sin(t * tau * 3 + j) > 0 else "#9c2420",
            )
    for i in range(10):
        d.point(
            (20 + i * 6 + round(sin(t * tau + i)), 2 + (i * 7 - int(t * 24)) % 12),
            "#ffdc57",
        )
    return im


def starfield(t):
    im = Image.new("RGB", SIZE, "#030419")
    d = ImageDraw.Draw(im)
    rng = Random(25)
    for speed, count, c in [(1, 55, "#515aa4"), (2, 18, "#7adfff"), (3, 6, "#fff4cc")]:
        for i in range(count):
            x = (rng.randrange(96) - round(t * 96 * speed)) % 96
            y = rng.randrange(16)
            if speed == 3:
                for j in [-1, 1]:
                    d.point(((x + j) % 96, y), "#9b9af9")
                    d.point((x, y + j), "#9b9af9")
            d.point((x, y), c)
    for x in [72 - round(t * 96), 168 - round(t * 96)]:
        d.ellipse((x - 5, 3, x + 5, 13), "#8532bd")
        d.ellipse((x - 4, 3, x + 4, 10), "#ff789d")
        d.line((x - 8, 10, x + 8, 5), "#ffcf77", 2)
        d.line((x - 8, 11, x + 8, 6), "#cf4566")
    return im


def heartbeat(t):
    """A small red pixel heart that beats twice per loop."""
    im = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(im)
    pulse = (1 - cos(tau * (2 * t + 0.01))) / 2
    color = (round(125 + 130 * pulse), round(12 + 35 * pulse), round(33 + 52 * pulse))
    rows = (
        "..###..###..",
        ".##########.",
        "############",
        "############",
        ".##########.",
        "..########..",
        "...######...",
        "....####....",
        ".....##.....",
    )
    for y, row in enumerate(rows):
        for x, pixel in enumerate(row):
            if pixel == "#":
                d.point((42 + x, 4 + y), color)
    d.line((45, 5, 46, 5), "#ffbbad")
    d.point((44, 6), "#ffbbad")
    for x in (40, 55):
        d.point((x, 7), (round(160 * pulse), 0, 0))
    return im


EFFECTS = {
    f.__name__: f
    for f in [
        cityscape,
        aquarium,
        aurora,
        train,
        fireplace,
        starfield,
        nativity,
        merry_christmas,
        heartbeat,
    ]
}
