"""Build a single looping Christmas GIF without modifying the LED panel."""

from christmas import inspect_payload
from PIL import Image, ImageSequence

from led_matrix.studio import action, artwork, encode, read_frames

# Keep the greeting, robes, and illuminated shelter distinct after quantization.
NATIVITY_COLORS = bytes.fromhex(
    "050822 332655 fff5db db914c 191942 ffcb4b 341832 b46a34 "
    "3974ed 2d967e 803020 ed9946 aa552b 844830 f2c265 28c5b7 "
    "ffca79 ffbf39 ffb886 eb5087 a37af7 ffc58f a3e8ff ffdaac "
    "ce7729 ffffeb 91deb1 662c13 d26c17 7575dd 342026 443044"
)


def build():
    combined = read_frames(artwork("merry_christmas_32"))
    palette = Image.new("P", (1, 1))
    palette.putpalette(NATIVITY_COLORS)
    with Image.open(artwork("nativity")) as im:
        for frame in ImageSequence.Iterator(im):
            indexed = frame.convert("RGB").quantize(
                palette=palette, dither=Image.Dither.NONE
            )
            combined["frames"].append(encode(indexed.convert("RGB").tobytes()))
            combined["delays"].append(frame.info["duration"])
    name = "christmas_loop"
    if not artwork(name).exists():
        print(action("save", dict(name=name, **combined), {"scale": 10}))
    assert inspect_payload(artwork(name)) == combined


if __name__ == "__main__":
    build()
