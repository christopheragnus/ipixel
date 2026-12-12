import argparse
import asyncio
import os
import re
import tomllib
from pathlib import Path

from . import bluetooth
from .preview import preview
from .renderer import EFFECTS, render
from .validator import validate


def main():
    cfg = tomllib.loads(Path("config.toml").read_text())
    p = argparse.ArgumentParser(prog="led")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("studio").add_argument("--port", type=int, default=8765)
    sub.add_parser("scan").add_argument("--seconds", type=float, default=12)
    r = sub.add_parser("render")
    r.add_argument("effect", choices=[*EFFECTS, "import", "sprite", "probe", "all"])
    r.add_argument("--source", type=Path)
    r.add_argument("--name")
    r.add_argument("--fps", type=int, default=cfg["fps"])
    r.add_argument("--seconds", type=float, default=cfg["seconds"])
    for cmd in ["info", "brightness", "text", "upload", "preview", "validate"]:
        s = sub.add_parser(cmd)
        if cmd not in ("preview", "validate"):
            s.add_argument(
                "--address", default=os.getenv("LED_ADDRESS") or cfg["address"]
            )
        if cmd in ("preview", "validate", "upload"):
            s.add_argument("path", type=Path)
        if cmd == "upload":
            s.add_argument("--slot", type=int, default=0)
        if cmd == "brightness":
            s.add_argument("level", type=int)
        if cmd == "text":
            s.add_argument("message")
    a = p.parse_args()
    if a.command == "studio":
        from .studio import serve

        return serve(cfg, a.port)
    try:
        if a.command == "render":
            if a.name and (
                a.effect == "all" or not re.fullmatch("[A-Za-z0-9_-]+", a.name)
            ):
                p.error("Use a simple name with a single effect")
            for e in EFFECTS if a.effect == "all" else [a.effect]:
                print(*render(e, a.name or e, a.fps, a.seconds, cfg["scale"], a.source))
        elif a.command == "list":
            for f in sorted(Path("animations").glob("*/animation.gif")):
                print(f.parent.name, f)
        else:
            if hasattr(a, "path") and not a.path.is_file():
                a.path = Path("animations") / a.path / "animation.gif"
            if a.command == "preview":
                print(preview(a.path, cfg["scale"]))
            elif a.command == "validate":
                print(validate(a.path))
            else:
                try:
                    print(asyncio.run(bluetooth.run(a, cfg)))
                except TimeoutError:
                    p.error("Bluetooth timed out. Check the panel before retrying.")
                except Exception as exc:  # noqa: BLE001 - normalize vendor and D-Bus errors at CLI boundary
                    p.error(
                        f"{a.command} failed ({type(exc).__name__}): {exc}. Check the connection before retrying."
                    )
    except (ValueError, OSError, OverflowError) as exc:
        p.error(str(exc))
