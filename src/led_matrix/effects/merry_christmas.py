"""The shepherds' fields, the light, and the angel procession."""

from math import cos, sin, tau

import numpy as np
from PIL import Image, ImageDraw

from .nativity import lettering

Y, X = np.indices((16, 96))
NIGHT = np.linspace((3, 4, 27), (38, 46, 108), 16)[:, None, :]
WARM = np.array([255, 182, 77])


def fade(t, a, b):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def hill(x):
    return round(12.6 + 1.0 * sin(x * 0.18 + 1) + 0.7 * cos(0.31 * x))


def sheep(d, x, facing, walk, graze):
    y = hill(x) - 1
    for leg in (-1, 1):
        d.point((x + leg * (1 + walk), y + 2), "#141127")
    d.line((x - 2, y, x + 2, y), "#fff2cf")
    d.line((x - 1, y - 1, x + 1, y - 1), "#fffee9")
    d.line((x - 1, y + 1, x + 1, y + 1), "#bdb5cb")
    head = x + 2 * facing
    d.rectangle(
        (min(head, head + facing), y - 1 + graze, max(head, head + facing), y + graze),
        "#090820",
    )
    d.point((head, y - 1 + graze), "#bc9074")


def shepherd(d, x, s, robe, look):
    y = 15
    d.polygon([(x, y - 6), (x - 2, y), (x + 2, y)], robe)
    d.line((x - s, y - 5, x - 2 * s, y), "#463151")
    d.rectangle((x - 1, 8, x + 1, 10), "#edac75")
    d.line((x - 1, 7, x + 1, 7), "#fbd693")
    d.line((x - s, 8, x - 2 * s, 11), "#b86d4e")
    d.point((x + s, 9 - look), "#231e34")
    d.line((x, 11, x + 3 * s, 11 - look), "#ffbf86")
    d.line(
        [
            (x + 3 * s, 15),
            (x + 3 * s, 7),
            (x + 4 * s, 6),
            (x + 5 * s, 7),
            (x + 5 * s, 8),
        ],
        "#e49646",
    )


def angel(d, x, y, beat):
    # Paired feathered wings fold down then sweep above the shoulders.
    for s in (-1, 1):
        for j in range(1, 6):
            top = y + round((beat - 0.38) * j * 0.55)
            d.line((x + s * j, top, x + s * j, top + (5 - j) // 2), "#b1eaff")
            d.point((x + s * j, top), "#fffefa")
    d.polygon([(x, y - 1), (x - 2, y + 3), (x + 2, y + 3)], "#fff8cf")
    d.line((x - 1, y + 2, x + 1, y + 2), "#ffc859")
    d.line((x - 1, y - 2, x + 1, y - 2), "#ffc28b")
    d.point((x, y - 1), "#ffe0b5")
    d.line((x - 1, y - 4, x + 1, y - 4), "#ffdd45")


def merry_christmas(t):
    t %= 1
    a = t * tau
    light = fade(t, 0.16, 0.29) * (1 - fade(t, 0.64, 0.79))
    title = fade(t, 0.72, 0.78) * (1 - fade(t, 0.94, 1))
    # The beam widens from a single star, then lights the valley.
    dx = abs(X - 48)
    beam = np.clip(1 - dx / (1 + Y * 1.5), 0, 1)
    glow = light * (0.44 * beam + 0.58 * np.exp(-((X - 48) ** 2 + (Y - 2) ** 2) / 15))
    glow += light * 0.16 * (abs(dx - Y * 0.96) < 0.7)
    angels = []
    for j in range(4):
        x = round(103 + 22 * j - (t - 0.28) * 400)
        if -8 <= x <= 103:
            y = round(4.15 + 0.45 * sin(5 * a + j))
            angels.append((x, y, sin(17 * a + j)))
            glow += 0.68 * np.exp(-((X - x) ** 2 / 18 + (Y - y + 1) ** 2 / 10))
    rgb = NIGHT + (np.round(glow * 14) / 14)[..., None] * WARM
    im = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for j in range(28):
        x = j * 37 % 96
        y = (j * 11 + j // 3) % 8
        v = round(110 + 85 * cos(a * 3 + j))
        d.point((x, y), (v, v, 225))
    if light > 0:
        r = round(3 * light)
        d.line((48 - r, 2, 48 + r, 2), "#ffdc74")
        d.line((48, 2 - r, 48, 2 + r), "ivory")
    for x in range(96):
        d.line((x, round(10 + 1.4 * sin(x * 0.13)), x, 15), "#195060")
        y = hill(x)
        d.line((x, y, x, 15), "#103739")
        d.point((x, y), "#56a068")
        if x % 5 == 0:
            d.point((x, 15), "#28604f")
    if light:
        # Carry the spill over both hills, behind the shepherds and flock.
        land = np.clip(1 - dx / 20, 0, 1) * (Y >= 9) * light
        pixels = np.asarray(im) + (np.round(land * 8) / 8)[..., None] * WARM * 0.35
        im = Image.fromarray(np.clip(pixels, 0, 255).astype("uint8"))
        d = ImageDraw.Draw(im)
    for j, base in enumerate((17, 29, 41, 54, 66, 78)):
        angle = a * (1 + j % 2) + j * 1.4
        x = base + round(3 * sin(angle))
        sheep(
            d,
            x,
            1 if cos(angle) > 0 else -1,
            int(sin(12 * a + j) > 0),
            int(light < 0.35 and sin(4 * a + j) > 0.2),
        )
    shepherd(d, 5, 1, "#ce5547", int(light > 0.25))
    shepherd(d, 90, -1, "#4587ed", int(light > 0.25))
    for args in angels:
        angel(d, *args)
    if title:
        overlay = im.copy()
        text = ImageDraw.Draw(overlay)
        words = lettering("Merry Christmas")
        x = (96 - words.width) // 2
        text.rectangle((x - 1, 0, x + words.width, 6), "#050727")
        text.bitmap((x, 0), words, fill="#fff3be")
        for cx in (x - 5, x + words.width + 4):
            r = round(1.5 + 0.6 * sin(6 * a))
            text.line((cx - r, 3, cx + r, 3), "#ffbe33")
            text.line((cx, 3 - r, cx, 3 + r), "#ffed88")
        im = Image.blend(im, overlay, title)
    return im
