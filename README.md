# iPixel Studio

Create, preview and edit looping GIFs for a 96 × 16 LED matrix. The browser
editor and command line work offline after setup. You only need Bluetooth
when connecting to a panel.

![Aquarium animation from the included library](previews/aquarium/preview.gif)

## Quick start on Linux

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

Use a Linux host with a Bluetooth Low Energy adapter and BlueZ running.
Power on the panel and disconnect the phone app before scanning.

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

- **CLI** uses `--address` first, then `LED_ADDRESS`, then `config.toml`.
  Once you've checked the device, run `uv run led upload aquarium` in the
  same terminal. The CLI applies the configured brightness (default 100%)
  before uploading.
- **Studio** starts with the address in `config.toml`. Under **Panel output**,
  click **Scan**, choose your Bluetooth panel, then click **Connect**.
  Studio verifies the 96 × 16 display before selecting it for all tabs until
  the server restarts. Each command reconnects automatically. Load an
  animation, review the brightness and slot, then click **Send to panel**.

Leave the slot at **0** for ordinary playback. A numbered slot can overwrite
saved content. Wait for the transfer to finish and check the display.
An acknowledgement confirms transfer only. After a timeout, check the panel
and run `uv run led info` before retrying. Brightness may already have changed.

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
