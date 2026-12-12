import json
from pathlib import Path

from PIL import Image, ImageSequence

from .validator import validate


def preview(path, scale):
    meta = validate(path)
    out = Path("previews") / (
        path.parent.name
        if path.name == "animation.gif" and path.parent.name
        else path.stem
    )
    out.mkdir(parents=True, exist_ok=True)
    with Image.open(path) as im:
        frames = [f.convert("RGB") for f in ImageSequence.Iterator(im)]
        delays = [f.info["duration"] for f in ImageSequence.Iterator(im)]
    big = [f.resize((96 * scale, 16 * scale), Image.Resampling.NEAREST) for f in frames]
    big[0].save(
        out / "preview.gif",
        save_all=True,
        append_images=big[1:],
        duration=delays if len(big) > 1 else delays[0],
        loop=0,
    )
    sheet = Image.new("RGB", (96, 179), "#343442")
    for i in range(10):
        sheet.paste(frames[round(i * (len(frames) - 1) / 9)], (0, 18 * i))
    sheet.resize((576, 1074), Image.Resampling.NEAREST).save(out / "sheet.png")
    (out / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta
