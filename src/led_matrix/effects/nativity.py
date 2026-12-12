"""A leftward scrolling blessing under the star of Bethlehem."""

from functools import lru_cache
from math import cos, sin, tau

from PIL import Image, ImageDraw

PHRASES = (
    "May the birth",
    "of the one",
    "true God,",
    "Jesus Christ,",
    "bestow peace",
    "and grace",
    "to all",
)


# Each base-32 digit is a row of a narrow seven-pixel letter.
GLYPHS = {
    "M": "hrllhhh",
    "m": "00qllll",
    "G": "6988b96",
    "J": "7111196",
    "C": "6988896",
    "a": "0061797",
    "b": "88e999e",
    "c": "0078887",
    "d": "1179997",
    "e": "0069f86",
    "f": "344e444",
    "g": "0079716",
    "h": "88e9999",
    "i": "1011111",
    "l": "1111111",
    "n": "00e9999",
    "o": "0069996",
    "p": "00e9e88",
    "r": "0065444",
    "s": "007861e",
    "t": "44e4443",
    "u": "0099997",
    "w": "00hhlla",
    "y": "0099716",
    ",": "0000012",
    "✝": "44v4444",
}


@lru_cache
def lettering(phrase):
    glyphs = []
    for ch in phrase:
        if ch == " ":
            glyphs.append(Image.new("L", (2, 7)))
            continue
        rows = [int(v, 32) for v in GLYPHS[ch]]
        width = max(rows).bit_length()
        glyph = Image.new("L", (width, 7))
        glyph.putdata(
            [255 * ((v >> bit) & 1) for v in rows for bit in reversed(range(width))]
        )
        glyphs.append(glyph)
    mask = Image.new("L", (sum(g.width + 1 for g in glyphs) - 1, 7))
    x = 0
    for glyph in glyphs:
        mask.paste(glyph, (x, 0))
        x += glyph.width + 1
    return mask


@lru_cache
def ribbon():
    # Leave five blank columns on either side of the cross.
    cross = lettering("✝")
    masks = [lettering(p) for p in PHRASES]
    width = sum(m.width for m in masks) + 3 * (len(masks) - 1) + cross.width + 10
    strip = Image.new("RGBA", (width, 7))
    draw = ImageDraw.Draw(strip)
    x = 0
    for phrase, mask in zip(PHRASES, masks, strict=True):
        gold = phrase in ("true God,", "Jesus Christ,")
        draw.bitmap((x, 0), mask, fill="#ffcb4b" if gold else "#fff5db")
        x += mask.width + 3
    draw.bitmap((width - cross.width - 5, 0), cross, fill="#ffcb4b")
    return strip


def scroll(band, t):
    strip = ribbon()
    x = 5 - round(t * strip.width)
    for left in (x - strip.width, x, x + strip.width):
        band.paste(strip, (left, 0), strip)


def caravan(d, t):
    # Row 7 separates the riders from the seven-pixel greeting.
    for j, robe in enumerate(("#eb5087", "#28c5b7", "#a37af7")):
        x = 5 + 23 * j
        gait = tau * ((19 + j) * t + j / 3)
        nod = int(sin(gait + 0.7) > 0.45)
        bob = int(cos(gait) < -0.5)
        swish = round(sin(tau * (11 * t + j / 3)))
        sand = "#db914c"
        for hip in (4, 9):
            step = round(sin(gait + (hip - 4) * 0.56))
            d.line((x + hip + 1, 13, x + hip + 1 - step, 15), "#844830")
            d.line((x + hip, 13, x + hip + step, 15), sand)
        d.line((x + 10, 12, x + 11 + swish, 14), "#b56940")
        d.rectangle((x + 3, 12, x + 10, 13), sand)
        d.line((x + 2, 10 + nod, x + 4, 13), sand)
        d.line((x, 10 + nod, x + 2, 10 + nod), "#ffca79")
        d.point((x + 2, 9 + nod), sand)
        d.point((x + 1, 11 + nod), "#ae6537")
        d.line((x + 8, 11, x + 9, 11), sand)
        d.rectangle((x + 5, 10 + bob, x + 7, 12), robe)
        d.point((x + 4, 11 + bob), "#ffcf88")
        d.line((x + 5, 9 + bob, x + 6, 9 + bob), "#ffdaac")
        d.line((x + 5, 8 + bob, x + 7, 8 + bob), "#ffbf39")
        d.point((x + 7, 9 + bob), robe)


def parallax(band, t):
    # Each layer travels one complete tile per loop, from farthest to nearest.
    d = ImageDraw.Draw(band)
    for base in range(-round(18 * t), band.width, 18):
        for i, top in enumerate((12, 11, 12, 13, 12, 11)):
            x = base + 3 * i
            d.rectangle((x, top, x + 2, 15), "#191942")
    for base in range(-round(35 * t), band.width, 35):
        for i, top in enumerate((13, 12, 14, 13, 14, 12, 13)):
            x = base + 5 * i
            d.rectangle((x, top, x + 4, 15), "#332655")
            if top == 12:
                d.line((x + 1, 11, x + 3, 11), "#332655")
            # Lamp brightness follows its building as it drifts.
            v = round(140 + 96 * sin(i * 5 + tau * t * 4))
            d.point((x + 2, top + 1), (v, round(v * 0.63), 46))


def nativity(t):
    t %= 1
    phase = t * len(PHRASES)
    pulse = (1 + cos(tau * phase)) / 2
    im = Image.new("RGB", (96, 16), "#050822")
    d = ImageDraw.Draw(im)
    for j, x in enumerate([1, 5, 18, 22, 28, 40, 55, 73, 86, 93]):
        v = round(110 + 86 * cos(tau * phase + j))
        d.point((x, j % 3 if x < 26 else 8 + j % 3), (v, v, 222))
    # A comet sweeps toward the star over the manger.
    x = round(105 - 110 * ((t * 5 + 0.18) % 1))
    for j, color in enumerate(("#fffad1", "#ffda6e", "#ea8934", "#9b5752", "#473360")):
        d.point((x + j, (2 if x + j < 26 else 9) - j // 3), color)
    band = im.crop((26, 0, 96, 16))
    parallax(band, t)
    caravan(ImageDraw.Draw(band), t)
    scroll(band, t)
    im.paste(band, (26, 0))
    # Timber shelter, with warm light around the cradle.
    d.polygon([(1, 8), (12, 3), (23, 8), (22, 15), (2, 15)], "#341832")
    d.ellipse((7, 6, 17, 15), "#803020")
    d.ellipse((9, 8, 15, 13), (210, round(94 + 40 * pulse), 23))
    for x in (2, 22):
        d.line((x, 8, x, 15), "#aa552b")
    d.line([(0, 8), (12, 3), (24, 8)], "#ed9946")
    d.line((0, 15, 24, 15), "#b46a34")
    # Mary in a blue mantle and Joseph with a shepherd's staff.
    d.polygon([(6, 7), (4, 14), (10, 14), (8, 8)], "#3974ed")
    d.rectangle((6, 7, 8, 9), "#ffb886")
    d.line([(5, 10), (5, 7), (6, 6), (8, 6)], "#a3e8ff")
    d.line((8, 11, 10, 12), "#9ceaff")
    d.polygon([(17, 6), (14, 14), (19, 14), (18, 8)], "#2d967e")
    d.rectangle((16, 6, 18, 8), "#ffc58f")
    d.line((16, 9, 17, 9), "#662c13")
    d.line([(16, 5), (18, 5), (19, 8)], "#e4a049")
    d.line([(20, 14), (20, 6), (21, 6)], "#f2c265")
    d.line((15, 11, 17, 10), "#91deb1")
    # Swaddled child, straw and crossed supports.
    d.rectangle((10, 10, 11, 11), "#ffdf99")
    d.line((12, 11, 14, 11), "ivory")
    d.line((9, 12, 15, 12), "#ffce4d")
    d.line((10, 13, 14, 13), "#ce7729")
    for x in (11, 13):
        d.point((x, 14), "#ffc464")
    glowing_star(im, pulse)
    return im


def glowing_star(im, pulse):
    """Fade the tips of the rays between pixels as the star expands."""
    radius = 2 + 3.5 * pulse
    reach = 1.4 + 3 * pulse
    for dy in range(-2, 5):
        for dx in range(-5, 6):
            distance = (dx**2 + dy**2) ** 0.5
            halo = max(0, 1 - distance / radius) ** 2
            ray = 0
            if not dx or not dy:
                ray = min(1, max(0, reach + 0.5 - distance))
            elif abs(dx) == abs(dy):
                ray = max(0, pulse - 0.3) / abs(dx)
            if not (halo or ray):
                continue
            x, y = 12 + dx, 2 + dy
            r, g, b = im.getpixel((x, y))
            warmth = halo * (60 + 160 * pulse)
            light = ray * (165 + 90 * pulse)
            im.putpixel(
                (x, y),
                (
                    min(255, round(r + warmth + light)),
                    min(255, round(g + 0.6 * warmth + 0.85 * light)),
                    min(255, round(b + 0.16 * warmth + 0.35 * light)),
                ),
            )
    im.putpixel((12, 2), (255, 255, 235))
