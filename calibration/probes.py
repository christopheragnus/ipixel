from pathlib import Path
from PIL import Image, ImageDraw
from led_matrix.effects import aurora
from led_matrix.validator import validate
from pypixelcolor.commands.send_image import _resize_image
import sys

folder = Path(__file__).parent


def size(path):
    return len(_resize_image(path.read_bytes(), True, 96, 16))


def generate(k):
    path = folder / f"{k}.gif"
    count = round(k / 1.75)
    for _ in range(4):
        frames = []
        for i in range(count):
            frame = aurora(i / count)
            d = ImageDraw.Draw(frame)
            d.rectangle((0, 0, 31, 15), "#000410")
            d.text((1, 1), f"{k}k", fill="#ffe183")
            d.line((32, 15, 32 + round(63 * i / (count - 1)), 15), "cyan")
            frames.append(frame)
        frames[0].save(
            path,
            save_all=True,
            append_images=frames[1:],
            loop=0,
            duration=100,
            optimize=False,
        )
        actual = size(path)
        if abs(actual - k * 1000) < 1000:
            break
        count = round(count * k * 1000 / actual)
    print(k, validate(path), actual)
    return frames[0]


if __name__ == "__main__":
    keys = list(map(int, sys.argv[1:]))
    sheet = Image.new("RGB", (96, 18 * len(keys)))
    for i, k in enumerate(keys):
        sheet.paste(generate(k), (0, i * 18))
    sheet.resize((384, sheet.height * 4), Image.Resampling.NEAREST).save(
        folder / "samples.png"
    )
