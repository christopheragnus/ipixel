from PIL import Image, ImageSequence

from .effects import SIZE


def validate(path):
    with Image.open(path) as im:
        if path.suffix.lower() != ".gif" or im.format != "GIF" or im.size != SIZE:
            raise ValueError("Expected a 96x16 GIF")
        if im.info.get("loop") != 0:
            raise ValueError("GIF must loop infinitely")
        delays = []
        for f in ImageSequence.Iterator(im):
            f.load()
            if f.size != SIZE or f.info.get("duration", 0) <= 0:
                raise ValueError("Invalid frame size or delay")
            delays.append(f.info["duration"])
    return {
        "width": 96,
        "height": 16,
        "frames": len(delays),
        "duration_ms": sum(delays),
        "fps": round(len(delays) * 1000 / sum(delays), 3),
        "bytes": path.stat().st_size,
        "loop": 0,
    }
