"""Loopback-only editor. Browser pixels are packed RGB, one string per frame."""

import asyncio
import base64
import io
import json
import re
import secrets
import tempfile
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

from bleak.exc import BleakDeviceNotFoundError
from PIL import Image, ImageOps, ImageSequence

from . import bluetooth
from .effects import SIZE
from .preview import preview
from .program import program

lock = threading.Lock()
root = Path(__file__).parent


def encode(data):
    return base64.b64encode(data).decode()


def decode(data):
    return base64.b64decode(data, validate=True)


def artwork(name):
    if not re.fullmatch(r"[\w-]{1,80}", name):
        raise ValueError("Use letters, digits, underscores or hyphens for the name")
    return Path("animations") / name / "animation.gif"


def read_frames(source, mode="fit", *, max_frames=500):
    frames = []
    delays = []
    with Image.open(source, formats=["PNG", "JPEG", "GIF", "WEBP"]) as im:
        if im.width * im.height > 20000000:
            raise ValueError("Image exceeds 20 megapixels")
        for i, f in enumerate(ImageSequence.Iterator(im)):
            if i >= max_frames or (i + 1) * im.width * im.height > 120000000:
                raise ValueError(
                    f"Use up to {max_frames} frames and 120 megapixels total"
                )
            img = ImageOps.exif_transpose(f).convert("RGBA")
            resize = {
                "fit": ImageOps.pad,
                "crop": ImageOps.fit,
                "stretch": lambda a, s, method: a.resize(s, method),
            }[mode]
            img = resize(img, SIZE, method=Image.Resampling.NEAREST)
            black = Image.new("RGB", SIZE)
            black.paste(img, mask=img.getchannel("A"))
            frames.append(encode(black.tobytes()))
            delays.append(max(10, round((f.info.get("duration") or 100) / 10) * 10))
    return {"frames": frames, "delays": delays}


def write_gif(data, *, max_frames=500):
    frames = data["frames"]
    delays = data["delays"]
    if (
        not 1 <= len(frames) <= max_frames
        or len(delays) != len(frames)
        or not all(type(d) == int and 10 <= d <= 655350 for d in delays)
    ):
        raise ValueError("Check frame count and delays")
    images = [Image.frombytes("RGB", SIZE, decode(f)) for f in frames]
    buf = io.BytesIO()
    images[0].save(
        buf,
        "GIF",
        save_all=True,
        append_images=images[1:],
        loop=0,
        duration=delays if len(images) > 1 else delays[0],
        optimize=False,
    )
    return buf.getvalue()


def slots(address, number=None, label="", source="Manual"):
    path = Path(".panel-slots.json")
    db = json.loads(path.read_text()) if path.exists() else {}
    records = db.setdefault(address.upper(), {})
    if number is not None:
        if not 1 <= number <= 255:
            raise ValueError("Choose a slot from 1 to 255")
        key = str(number)
        if label:
            records[key] = {
                "label": label[:100],
                "source": source,
                "date": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
        else:
            records.pop(key, None)
        tmp = path.with_suffix(".tmp.json")
        tmp.write_text(json.dumps(db, indent=2))
        tmp.replace(path)
    return records


# Stop requests run on a separate HTTP thread from the active transfer.
transfers = {}
transfer_lock = threading.Lock()


async def run_device(args, cfg, stop):
    if stop is None:
        return await bluetooth.run(args, cfg)
    if stop.is_set():
        raise bluetooth.UploadStopped

    task = asyncio.create_task(bluetooth.run(args, cfg))
    try:
        while not task.done():
            await asyncio.wait({task}, timeout=0.1)
            if stop.is_set() and not task.done() and args.cancellable:
                task.cancel()
                break
        return await task
    except asyncio.CancelledError:
        if stop.is_set():
            raise bluetooth.UploadStopped from None
        raise


def action(op, data, cfg, progress=None, stop=None):
    if op == "stop":
        with transfer_lock:
            event = transfers.get(data.get("id"))
            if event is None:
                return {"active": False}
            event.set()
        return {"active": True}
    if op == "library":
        names = [
            p.parent.name
            for p in sorted(Path("animations").glob("*/animation.gif"))
            if re.fullmatch(r"[\w-]{1,80}", p.parent.name)
        ]
        return {
            "names": names,
            "address": cfg["address"],
            "brightness": cfg["brightness"],
            "lastBrightness": cfg.get("sent_levels", {}).get(cfg["address"]),
        }
    if op == "load":
        return read_frames(artwork(data["name"]))
    if op == "import":
        return read_frames(io.BytesIO(decode(data["file"])), data["mode"])
    if op == "export":
        return {"gif": encode(write_gif(data))}
    # Slot history is replaced atomically and is safe to read during uploads.
    if op == "slots":
        return slots(cfg["address"])
    if not lock.acquire(False):
        raise ValueError("Panel or library busy. Try again shortly.")
    try:
        if op == "scan":
            try:
                devices = asyncio.run(bluetooth.discover(10))
            except TimeoutError as exc:
                raise ValueError(
                    "Scan timed out. Check Bluetooth access and retry."
                ) from exc
            cfg["discovered"] = {
                d.address: d.name
                for d in devices
                if re.search(r"(?<![A-Za-z])LED", d.name)
            }
            return {"devices": cfg["discovered"]}
        if op != "save" and data.get("expectedAddress", cfg.get("address")) != cfg.get(
            "address"
        ):
            raise ValueError(
                "Panel changed in another tab. Save edits and reload Studio."
            )
        if op == "program":
            if progress is None or data.get("confirmed") is not True:
                raise ValueError("Confirm the program and destination slots first")
            entries = [
                (item["slot"], artwork(item["name"]), item.get("repeats", 1))
                for item in data["entries"]
            ]
            return asyncio.run(
                program(entries, cfg, progress, slots, read_frames, write_gif)
            )
        if op == "save":
            path = artwork(data["name"])
            gif = write_gif(data)
            if path.parent.exists():
                raise ValueError("Name already used. Choose a new name.")
            path.parent.mkdir(parents=True)
            path.write_bytes(gif)
            with Image.open(path) as im:
                for i, f in enumerate(ImageSequence.Iterator(im)):
                    f.convert("RGB").save(path.parent / f"frame-{i:03}.png")
            return preview(path, cfg["scale"])
        if op == "note":
            return slots(cfg["address"], int(data["slot"]), data["label"].strip())
        if op not in ("connect", "upload", "info", "brightness", "show", "orientation"):
            raise ValueError("Unknown operation")
        address = cfg["address"]
        if op == "connect":
            address = data.get("address")
            if not isinstance(address, str) or address not in cfg.get("discovered", {}):
                raise ValueError("Scan again and choose a discovered panel.")
        if op == "brightness" and type(data.get("brightness")) is not int:
            raise ValueError("Brightness must be an integer from 0 to 100")
        args = SimpleNamespace(
            command=op,
            progress=progress,
            stop=stop,
            cancellable=True,
            address=address,
            slot=int(data.get("slot", 0)),
            orientation=data.get("orientation"),
            level=int(data.get("brightness", cfg["brightness"])),
        )
        with tempfile.TemporaryDirectory() as tmp:
            if op == "upload":
                args.path = Path(tmp) / "animation.gif"
                args.path.write_bytes(write_gif(data))
                if progress:
                    progress(stage="Connecting to panel")
            try:
                message = asyncio.run(run_device(args, cfg, stop))
            except BleakDeviceNotFoundError as exc:
                raise ValueError(
                    f"Panel not found. Check power and disconnect the phone app. If BlueZ still shows Connected, run bluetoothctl disconnect {args.address} and try Check panel again."
                ) from exc
            except TimeoutError as exc:
                raise ValueError(
                    f"Bluetooth {op} timed out. Check the panel before retrying."
                ) from exc
            if op == "connect":
                cfg["address"] = address
            if op in ("brightness", "upload"):
                # Reuse the last successful setting when Studio is refreshed.
                cfg["brightness"] = args.level
                cfg.setdefault("sent_levels", {})[address] = args.level
            if op == "upload" and args.slot:
                try:
                    slots(
                        args.address,
                        args.slot,
                        str(data.get("name") or "Untitled"),
                        "Studio upload",
                    )
                except (OSError, ValueError, TypeError) as exc:
                    message += f". Could not log slot locally: {exc}"
            return {
                "message": message,
                "address": address,
                "lastBrightness": cfg.get("sent_levels", {}).get(address),
            }
    finally:
        lock.release()


class Handler(BaseHTTPRequestHandler):
    def respond(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        files = {
            "/": ("studio.html", "text/html; charset=utf-8"),
            "/studio.js": ("studio.js", "text/javascript; charset=utf-8"),
            "/studio.css": ("studio.css", "text/css"),
        }
        if self.path not in files:
            return self.send_error(404)
        name, mime = files[self.path]
        self.respond((root / name).read_bytes(), mime)

    def transfer(self, data, playlist=False):
        # HTTP/1.0 closes the stream after the final newline-delimited event.
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        def emit(**event):
            try:
                self.wfile.write((json.dumps(event) + "\n").encode())
            except OSError:
                # Closing the browser must not interrupt an in-flight write.
                pass

        if playlist:
            try:
                result = action("program", data, self.server.cfg, progress=emit)
            except Exception as exc:  # noqa: BLE001 - preserve device error for browser
                emit(error=f"Program incomplete. {str(exc) or type(exc).__name__}")
            else:
                emit(done=True, **result)
            return

        token = secrets.token_hex(16)
        stop = threading.Event()
        with transfer_lock:
            transfers[token] = stop
        try:
            emit(stage="Preparing GIF", id=token)
            result = action("upload", data, self.server.cfg, progress=emit, stop=stop)
        except bluetooth.UploadStopped:
            emit(
                done=True,
                stopped=True,
                message="Transfer stopped. Check the panel before retrying.",
            )
        except Exception as exc:  # noqa: BLE001 - send device errors over the open stream
            emit(error=str(exc) or type(exc).__name__)
        else:
            emit(done=True, **result)
        finally:
            with transfer_lock:
                transfers.pop(token, None)

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (
            self.headers.get("Host") != host
            or self.headers.get("Origin") != "http://" + host
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send_error(403)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 16000000:
                raise ValueError("File too large (11 MB maximum)")
            data = json.loads(self.rfile.read(n))
            if self.path in ("/transfer", "/program"):
                return self.transfer(data, self.path == "/program")
            result = action(self.path[1:], data, self.server.cfg)
        except Exception as exc:  # noqa: BLE001 - report device and image errors to editor
            return self.respond(
                json.dumps({"error": str(exc) or type(exc).__name__}).encode(),
                status=400,
            )
        self.respond(json.dumps(result).encode())


def serve(cfg, port):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.cfg = cfg
        print(f"Pixel studio at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
