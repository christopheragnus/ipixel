"""Run manually from workspace root. Temporary playback only."""

import asyncio
import json
import logging
import sys
import time
import tomllib
from pathlib import Path

from pypixelcolor import AsyncClient
from led_matrix.validator import validate


class Monitor(logging.Handler):
    def emit(self, record):
        msg = record.getMessage()
        if msg.startswith("Notify frame:"):
            self.events.append(msg.split()[-1])
            if len(self.events) % 5 == 0:
                print("ACKs", len(self.events), self.events[-1], flush=True)


async def main(keys):
    from probes import size, folder

    cfg = tomllib.loads(Path("config.toml").read_text())
    monitor = Monitor()
    monitor.events = []
    logger = logging.getLogger("pypixelcolor.lib.transport.ack_manager")
    logger.addHandler(monitor)
    logger.setLevel(logging.DEBUG)
    async with AsyncClient(cfg["address"]) as panel:
        info = panel.get_device_info()
        print(info)
        if (info.width, info.height) != (96, 16):
            raise ValueError("Different dimensions")
        for key in keys:
            path = (
                Path("animations/nativity/animation.gif")
                if key == "nativity"
                else folder / f"{int(key)}.gif"
            )
            row = dict(
                probe=key, address=cfg["address"], payload=size(path), **validate(path)
            )
            print("Starting", row, flush=True)
            monitor.events = []
            start = time.monotonic()
            try:
                async with asyncio.timeout(cfg["upload_timeout"]):
                    await panel.send_image(path, save_slot=0)
                row["result"] = "acknowledged"
            except Exception as exc:
                row["result"] = repr(exc)
            row["seconds"] = round(time.monotonic() - start, 2)
            row["acks"] = monitor.events.copy()
            with (folder / "results.jsonl").open("a") as out:
                print(json.dumps(row), file=out)
            print(row, flush=True)
            if row["result"] != "acknowledged":
                break
            await asyncio.sleep(4)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
