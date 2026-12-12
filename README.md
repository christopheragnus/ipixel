# iPixel Studio

iPixel Studio turns drawings, text, images and GIFs into looping animations
for a **96 × 16 iPixel LED panel**. You can preview an animation at a larger
size on your computer, export the panel-sized GIF or send it to the display
over Bluetooth Low Energy (BLE).

![Aquarium animation from the included library](previews/aquarium/preview.gif)

## How it works

- **Edit in the browser.** Start with a blank canvas or one of 13 included
  animations. Draw pixels, render editable text, import artwork, reorder
  frames and adjust how long each frame stays on screen.
- **Render from the command line.** Generate effects such as a cityscape or
  aquarium, scroll a sprite across the panel, or convert an existing GIF.
  Each render produces a 96 × 16 GIF, individual frames and enlarged previews.
- **Play on a panel.** Send one animation for immediate playback or build
  an ordered program of saved slots with a play count for each animation.
  Studio can also adjust brightness and orientation.

The browser talks to a local Python server, which uses your computer's
Bluetooth adapter. Editing, rendering and previewing work offline after
setup, even without a panel.

## Quick start on macOS or Linux

You'll need Git, [uv](https://docs.astral.sh/uv/getting-started/installation/)
and access to this private repository. The project requires Python 3.12 or
newer. If needed, uv can download a compatible Python during setup.

Set `REPOSITORY_URL` to the clone URL from the repository's Code menu.

```sh
git clone "$REPOSITORY_URL" ipixel
cd ipixel
cp -n config.example.toml config.toml
uv sync --locked
uv run led studio
```

Open **[http://127.0.0.1:8765/](http://127.0.0.1:8765/)** on the same
computer. Keep the terminal open while using Studio.

1. In **Library**, choose `aquarium` to play one of the 13 included animations.
2. Use **Draw** to edit pixels or **Frames** to adjust timing.
3. Choose **Save copy** and give the animation a new name. Unsaved edits
   live in the browser tab. **GIF** downloads a copy to your computer.

Press **Ctrl+C** in the terminal to stop Studio. To start it again, run
`uv run led studio` from the repository root. All `led` commands read
`config.toml` from the current directory. Git ignores this local file.
The [example configuration](config.example.toml) leaves the address blank.

## Render from the command line

In a terminal at the repository root, list the library and render a new
five-second animation at 10 frames per second.

```sh
uv run led list
uv run led render cityscape --name rain --fps 10 --seconds 5
uv run led validate rain
```

Open `previews/rain/preview.gif` in a browser to see the enlarged animation.
The panel-ready file is `animations/rain/animation.gif`. Validation checks
the dimensions, frame decoding, delays and infinite loop setting.

Use a unique name for each version. Reusing a name replaces the GIF, frame
PNGs and previews. Git ignores newly created animation and preview folders
by default. The [included GIFs](animations/) and [their previews](previews/)
are already tracked.

Run `uv run led render --help` for the full list of effects. To use your
own artwork, replace the source path in either example with a local file.

```sh
uv run led render import --source artwork.gif --name artwork
uv run led render sprite --source fish.png --name swimming
```

## Connect a panel over Bluetooth (optional)

Turn on Bluetooth, power on the panel and disconnect the phone app.
On macOS, allow Bluetooth access when prompted. On Linux, use a BLE
adapter with BlueZ running.

### From Studio

1. Under **Panel output**, click **Scan**, select your panel and click
   **Connect**. Studio checks the display size and uses that panel for all
   tabs until the server restarts. Each command reconnects automatically.
2. Choose an animation and review **Target brightness**. The default is
   100%. **Last sent by Studio** shows the last successful setting for that
   panel in this server session. The panel's current brightness is unavailable.
3. Leave **Save slot** at **0** for ordinary playback and click **Send to
   panel**. A numbered slot can overwrite saved content.

To use the same panel after a restart, copy its identifier into the
`address` field in your local `config.toml`.

### From the command line

```sh
uv run led scan --seconds 20
```

**Check the address before sending anything.** Replace the example below
with the address printed by the scan and check that `info` reports the
intended 96 × 16 display.

```sh
export LED_ADDRESS="AA:BB:CC:DD:EE:FF"
uv run led info
```

The CLI uses `--address` first, then `LED_ADDRESS`, then `config.toml`.
Once you've checked the device, run `uv run led upload aquarium` in the
same terminal. The CLI applies the configured brightness before uploading.

Wait for the transfer to finish and check the display.
An acknowledgement confirms transfer only. After a timeout, check the panel
and run `uv run led info` before retrying. Brightness may already have changed.

## Rotate animations with a Program List

Open **Slots → Program List**. Choose a library animation for each unique
slot (1–100) and use the arrows to set playback order. **Repeat count**
means total plays per turn. For example, set slot 1 to `merry_christmas_32`
with a count of 1 and slot 2 to `nativity` with a count of 3 to play the
greeting once and the nativity scene three times per rotation.

Studio repeats the frames inside the uploaded GIF, preserving the original
library file. Each source can contain up to 500 frames and each expanded
entry up to 1,500. More plays increase transfer time.

**Send program** replaces the active program and overwrites the listed
slots. Review the confirmation and keep the panel powered on until the
transfer finishes. Program uploads leave brightness unchanged. Check the
display to verify rotation. Some panels show only the LED logo after
accepting a program. For those panels, try the combined `christmas_loop`
GIF in slot 0. Slot history records local uploads and notes only.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| Git cannot find the repository | Sign in to GitHub with an account that has access. Copy the HTTPS or SSH URL from the repository's Code menu. |
| uv cannot write to its cache | Run `export UV_CACHE_DIR=/tmp/ipixel-cache` in the same shell and retry `uv sync --locked`. |
| Port 8765 is busy | Run `uv run led studio --port 8766` and open [http://127.0.0.1:8766/](http://127.0.0.1:8766/). |
| Scan finds no panel | Check power, disconnect the phone app and run `systemctl is-active bluetooth` on a systemd host. The scan filters for names containing `LED`. |

## Development

`uv sync --locked` installs the test and lint tools. Both checks run without
a panel.

```sh
uv run pytest -q
uv run ruff check src tests
```

See [AGENTS.md](AGENTS.md) for the animation workflow, playback checks and
known limitations of numbered slots and program lists.
