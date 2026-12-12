from PIL import Image, ImageOps, ImageSequence

from .effects import SIZE


def imported(path, count, sprite=False):
    with Image.open(path) as source:
        frames = [f.convert("RGBA") for f in ImageSequence.Iterator(source)]
    for i in range(count):
        f = frames[i * len(frames) // count]
        im = Image.new("RGB", SIZE)
        if sprite:
            f.thumbnail(SIZE, Image.Resampling.NEAREST)
            x = round(96 * i / count)
            for left in (x - 96, x):
                im.paste(f, (left, (16 - f.height) // 2), f)
        else:
            f = ImageOps.contain(f, SIZE, Image.Resampling.NEAREST)
            im.paste(f, ((96 - f.width) // 2, (16 - f.height) // 2), f)
        yield im
