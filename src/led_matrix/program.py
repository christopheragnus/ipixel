"""Native iPixel program lists. Prepare every GIF before changing panel state."""

import asyncio
import struct
import zlib
from io import BytesIO
from time import monotonic

from pypixelcolor import AsyncClient
from pypixelcolor.commands.send_image import send_image
from pypixelcolor.lib.constants import NOTIFY_UUID
from pypixelcolor.lib.transport.send_plan import send_plan, single_window_plan

from .effects import SIZE
from .validator import validate


def list_command(numbers):
    # The 0x8008 program command takes a little-endian length and slot count.
    if not 1 <= len(numbers) <= 100 or any(
        type(n) is not int or not 1 <= n <= 100 for n in numbers
    ):
        raise ValueError("Choose numbered slots from 1 to 100")
    if len(set(numbers)) != len(numbers):
        raise ValueError("Choose a different slot for each entry")
    return struct.pack("<HHH", 6 + len(numbers), 0x8008, len(numbers)) + bytes(numbers)


def prepare(path, number, info, decode):
    if validate(path)["frames"] > 500:
        raise ValueError(f"Too many frames in {path}")
    plan = send_image(path, device_info=info, save_slot=number)
    plan.windows = list(plan.windows)
    payload = b"".join(w.data[15:] for w in plan.windows)
    footer = struct.pack("<IIBB", len(payload), zlib.crc32(payload), 2, number)
    if any(w.data[5:15] != footer for w in plan.windows):
        raise ValueError(f"Invalid slot or checksum for {path}")
    if decode(BytesIO(payload)) != decode(path):
        raise ValueError(f"Bluetooth encoding changed the frames or timing of {path}")
    return plan


async def program(entries, cfg, progress, record, decode):
    command = list_command([n for n, _ in entries])
    progress(stage="Checking animations")
    # Validate and encode everything up front. The device must receive only
    # the listed slot uploads after the program command, without interleaving.
    from types import SimpleNamespace

    info = SimpleNamespace(width=SIZE[0], height=SIZE[1])
    plans = [prepare(path, n, info, decode) for n, path in entries]
    total = sum(len(w.data) for p in plans for w in p.windows)
    progress(stage="Connecting to panel", total=total, sent=0, elapsed=0)
    async with asyncio.timeout(cfg["timeout"]) as deadline:
        async with AsyncClient(cfg["address"]) as client:
            actual = client.get_device_info()
            if (actual.width, actual.height) != SIZE:
                raise ValueError("Expected a 96 × 16 panel")
            session = client._session
            transport = session._client
            ack = session._ack_mgr
            notify = ack.make_notify_handler()
            replies = []

            def capture(sender, data):
                if len(data) == 5 and data[0] == 5:
                    replies.append(data[4])
                notify(sender, data)

            await transport.stop_notify(NOTIFY_UUID)
            await transport.start_notify(NOTIFY_UUID, capture)
            start = monotonic()

            class Meter:
                sent = 0
                last = start

                async def write_gatt_char(self, uuid, chunk, **kwargs):
                    await transport.write_gatt_char(uuid, chunk, **kwargs)
                    self.sent += len(chunk)
                    now = monotonic()
                    if now - self.last >= 0.3 or self.sent == total:
                        self.last = now
                        progress(
                            stage=f"Sending slot {number}",
                            sent=self.sent,
                            total=total,
                            elapsed=now - start,
                        )

            meter = Meter()
            await send_plan(transport, single_window_plan("program", command), ack)
            if not replies or replies[-1] != 1:
                raise RuntimeError(f"Program list not accepted (reply {replies})")
            progress(
                stage="List accepted",
                ack=replies[-1],
                sent=0,
                total=total,
                elapsed=monotonic() - start,
            )
            warnings = []
            for (number, path), plan in zip(entries, plans, strict=True):
                deadline.reschedule(
                    asyncio.get_running_loop().time() + cfg.get("upload_timeout", 600)
                )
                replies.clear()
                await send_plan(meter, plan, ack, ack_timeout=25)
                if not replies or replies[-1] != 3 or 0 in replies:
                    raise RuntimeError(
                        f"Check slot {number}, unexpected reply {replies}"
                    )
                progress(
                    stage=f"Slot {number} accepted",
                    ack=replies[-1],
                    sent=meter.sent,
                    total=total,
                    elapsed=monotonic() - start,
                )
                try:
                    record(cfg["address"], number, path.parent.name, "Program upload")
                except (OSError, ValueError, TypeError) as exc:
                    warnings.append(f"Slot {number} history unavailable ({exc})")
    progress(stage="Confirmed", sent=total, total=total, elapsed=monotonic() - start)
    return {
        "message": "Panel acknowledged slots "
        + ", ".join(str(n) for n, _ in entries)
        + ". Check rotation on the display. "
        + " ".join(warnings)
    }
