"""Create a reduced-colour comparison from the saved short animation.

Run with uv run python calibration/christmas.py. No Bluetooth writes.
"""

import zlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image, ImageSequence
from pypixelcolor.commands.send_image import send_image

from led_matrix.preview import preview
from led_matrix.studio import artwork, encode, read_frames, write_gif

# Preserve the title, the shepherds' clothing, and the brightest angel colours.
COLORS = bytes.fromhex(
    "04051c 10143a 222855 195060 103739 56a068 fffce6 ffd16a "
    "c4623f 4587ed 9595ea 552e49 926354 3f6154 130f1a bdb5cb "
    "101539 171d48 22274c 0b102f 0b091d 040312 496d51 947760 "
    "eb8758 ffebbc b1eaff ce5547 8d82c6 724454 33203b 463151"
)


def inspect_payload(path):
    data = read_frames(path)
    with TemporaryDirectory() as tmp:
        copy = Path(tmp) / "studio.gif"
        copy.write_bytes(write_gif(data))
        plan = send_image(
            copy, device_info=SimpleNamespace(width=96, height=16), save_slot=0
        )
    # Each pypixelcolor 0.5 GIF window has 15 bytes of framing.
    payload = b"".join(w.data[15:] for w in plan.windows)
    for w in plan.windows:
        assert len(payload) == int.from_bytes(w.data[5:9], "little")
        assert zlib.crc32(payload) == int.from_bytes(w.data[9:13], "little")
    assert data == read_frames(BytesIO(payload))
    patterns = []
    with Image.open(BytesIO(payload)) as im:
        ms = 0
        for frame in ImageSequence.Iterator(im):
            entries = len(frame._frame_palette.palette) // 3
            if not patterns or patterns[-1][1] != entries:
                patterns.append((ms, entries))
            ms += frame.info["duration"]
    print(
        path,
        len(payload),
        "bytes",
        len(plan.windows),
        "windows; palette changes (ms, entries)",
        patterns,
    )
    return data


def single_window(source):
    """Control for block boundaries. Keep the timeline but sample fewer frames."""
    data = read_frames(source)
    assert len(data["frames"]) == 64
    samples = [0, 6, 12, 16, 20, 23, 26, 29, 32, 35, 38, 41, 44, 47, 50, 54, 60]
    delays = [
        sum(data["delays"][i:j])
        for i, j in zip(samples, samples[1:] + [64], strict=True)
    ]
    path = Path(__file__).parent / "christmas_single_block.gif"
    path.write_bytes(
        write_gif({"frames": [data["frames"][i] for i in samples], "delays": delays})
    )
    assert inspect_payload(path)["delays"] == delays


def build():
    src = artwork("merry_christmas_short")
    target = artwork("merry_christmas_32")
    data = inspect_payload(src)
    palette = Image.new("P", (1, 1))
    palette.putpalette(COLORS)
    with Image.open(src) as im:
        frames = [
            f.convert("RGB")
            .quantize(palette=palette, dither=Image.Dither.NONE)
            .convert("RGB")
            for f in ImageSequence.Iterator(im)
        ]
    reduced = write_gif(
        {"frames": [encode(f.tobytes()) for f in frames], "delays": data["delays"]}
    )
    if target.exists() and target.read_bytes() != reduced:
        raise FileExistsError(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(reduced)
    for i, frame in enumerate(frames):
        frame.save(target.parent / f"frame-{i:03}.png")
    assert inspect_payload(target)["delays"] == data["delays"]
    print(preview(target, 10))
    single_window(target)


if __name__ == "__main__":
    build()
