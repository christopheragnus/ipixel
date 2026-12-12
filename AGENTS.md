# LED Matrix Animation Studio

Run from this directory on Linux. For a fresh clone, copy
`config.example.toml` to `config.toml` and keep your panel address local. Install with `uv sync --locked`. Use
`uv run led` or the installed `.venv/bin/led`. Rendering and testing are offline.
When the user cache is read-only, set `UV_CACHE_DIR=/tmp/ipixel-cache`.
BLE commands need host BlueZ access and the phone app disconnected.

## Commands

```sh
uv run led scan --seconds 20
uv run led info
uv run led render all
uv run led render cityscape --name rain --fps 10 --seconds 5
uv run led render sprite --source assets/sprites/fish.png --name fish
uv run led render import --source artwork.gif --name artwork
uv run led list
uv run led preview rain
uv run led validate rain
uv run led upload rain
uv run led upload rain --slot 1
uv run led brightness 30
uv run led text "Hello"
uv run led render probe --fps 15 --seconds 5
uv run pytest -q
uv run ruff check src tests
```

The six built-ins are cityscape, aquarium, aurora, train, fireplace and starfield.
Preview, validate and upload also accept GIF paths. Config defaults live in
`config.toml`. Device commands prefer --address over LED_ADDRESS over config.
Scan filters names containing LED. Check info before targeting a new device.
Uploads set configured brightness first. Slot zero requests ordinary playback.
Use a positive slot only when explicitly requested, as it may replace saved content.
After disconnects or timeouts check the screen and run info before retrying.
Brightness may already have changed.

## Art workflow

1. Plan silhouettes, color contrast, motion and the loop boundary.
2. Add a function in src/led_matrix/effects and register it in EFFECTS.
   Return a 96×16 RGB Pillow image for phase t. Use integer cycles, wrapped
   positions and seeded randomness. Phase 1 must match phase 0.
3. Keep source assets under assets/. Import fits artwork on black, including
   AI-generated PNGs. Sprite scrolls an alpha-composited asset horizontally.
   Animated imports sample by frame index over the requested duration.
   For video, optionally run `ffmpeg -i clip.mp4 -t 5 -vf fps=10 artwork.gif`
   before importing. No model, server or video tool is needed for built-ins.
4. Render with a unique name to retain earlier versions. Reusing a name
   replaces its GIF, frame PNGs and previews. Inspect animations/NAME/frame-*.png,
   previews/NAME/preview.gif (10×), sheet.png and metadata.json. Compare
   first and last, refine, render again, validate and run tests.
5. Upload only when requested. The file is animations/NAME/animation.gif.
   The validator checks native size, decoding, positive delays and infinite loop.
   Adjacent identical frames may merge while retaining their combined delay.
   GIF timing rounds to centiseconds. The 500-frame and 100-fps renderer caps
   are local safeguards. Hardware limits are unknown.
6. For playback checks, render probe at different rates and durations, inspect
   and validate each, then upload when authorized. Film the frame counter and
   time several loops. Compare observed frame progression and loop period to
   metadata. Record file bytes, count, rate and transfer result separately.
   The BLE library may re-encode the GIF. A completed transfer alone does
   not establish actual playback speed or maximum capacity.

## Browser editor

Run `uv run led studio` from the project root and open http://127.0.0.1:8765/
on the same computer. Use `--port 8766` if needed. Stop with Ctrl+C.
The server serves only the editor and its local API. Bluetooth uses the
configured panel address from config.toml. Check panel reads device info.
Send to panel sends the current canvas and applies brightness. Slot 0
requests ordinary playback. Confirm any numbered slot before writing.
Use Panel output → Apply brightness to send the slider value (0–100%)
without uploading or changing slots. Refreshing Studio reuses the last
successful brightness setting for this server session. Restarting Studio
loads the configured default into the slider without sending it.
Under Panel output, select Orientation and click Apply orientation to send
only the display setting. Normal (0) restores the default view. Rotate 180°
(1) is for upside-down mounting. Modes 2 and 3 are unverified on this panel.
The selector shows the requested setting and cannot read back the current mode.

Load a library item or choose New. Draw edits the current frame. Frames
changes sequencing and delay. Render text or Import to canvas replaces
the entire animation. Text is rasterized into editable pixels. Save copy
writes a new library item with a GIF, PNG frames and previews. Unsaved
edits live in the tab. GIF downloads the animation and PNG exports the
current drawing. Keep the server running while editing or transferring.

The Slots tab records successful numbered Studio uploads and manual notes
per device in .panel-slots.json. This is local history, not a device inventory.
Unknown does not mean empty. Show on panel requests playback without
writing content. Selecting an empty slot did not reliably start rotation on this
panel. Check each recorded slot individually before diagnosing playback. Manual notes and forgetting records never change the panel.

Studio streams upload progress through POST /transfer. The meter counts
completed Bluetooth writes including protocol headers. Speed is the average
since the first transfer stage. Remaining time is an estimate. The last
percent waits for the panel acknowledgement. Acknowledgement confirms
transfer only, not visual playback. Closing a tab does not cancel an upload.

## Program List

Open Slots → Program List to build an ordered set of saved animations.
Use unique slots 1–100 and review the explicit list of writes. Start with GIFs
already tested on the panel. The editor seeds its rows from local upload
history and remembers successful program order in this browser. The panel
does not report which program is active.

Send program streams POST /program. Studio validates all encoded frames,
delays and checksums before requesting the list, then uploads each selected
slot over one connection. It leaves brightness unchanged. Keep the panel on
and avoid other Bluetooth commands until completion. Program uploads have
no mid-list Stop control because interruption can leave the panel partially
configured. A failed upload may leave earlier slots changed. Check the
display before retrying. Show on panel sends a one-entry list command and
can disrupt rotation. Selecting an empty slot is unreliable on this device.

On the tested panel, the two-entry program for merry_christmas_32 and
nativity was acknowledged but the user observed only the LED logo.
Do not assume a successful program transfer enabled rotation. Avoid
repeating this sequence as a recovery step. The local christmas_loop
combines the scenes with a 32-entry colour table per frame. Rebuild or
verify it with uv run python calibration/christmas_loop.py. No upload is
performed by that script.
