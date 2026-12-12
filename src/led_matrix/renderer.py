import itertools
from pathlib import Path

from PIL import Image, ImageDraw

from .assets import imported
from .effects import EFFECTS, SIZE
from .preview import preview


def probe(i):
    im = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(im)
    d.text((1, 0), f"{i:03}", fill="white")
    d.rectangle((24 + i % 70, 2, 25 + i % 70, 13), "cyan")
    return im


def render(effect, name, fps, seconds, scale, source=None):
    count = round(fps * seconds)
    if not 1 <= fps <= 100 or not 1 <= count <= 500:
        raise ValueError("Use 1–100 fps and 1–500 frames")
    if effect in ("sprite", "import"):
        if not source:
            raise ValueError("Provide --source FILE")
        frames = list(imported(source, count, effect == "sprite"))
    elif effect == "probe":
        frames = [probe(i) for i in range(count)]
    else:
        frames = [EFFECTS[effect](i / count) for i in range(count)]
    folder = Path("animations") / name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "animation.gif"
    ticks = [round(i * 100 / fps) * 10 for i in range(count + 1)]
    delays = [b - a for a, b in itertools.pairwise(ticks)]
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=delays if count > 1 else delays[0],
        loop=0,
        optimize=False,
    )
    for old in folder.glob("frame-[0-9][0-9][0-9].png"):
        old.unlink()
    for i, f in enumerate(frames):
        f.save(folder / f"frame-{i:03}.png")
    return path, preview(path, scale)
