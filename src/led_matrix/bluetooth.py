import asyncio
from time import monotonic

from pypixelcolor import AsyncClient, scan_devices
from pypixelcolor.commands.send_image import send_image
from pypixelcolor.lib.transport.send_plan import send_plan

from .effects import SIZE
from .validator import validate


class UploadStopped(Exception):
    """The user stopped an upload before its last write."""


async def send_with_progress(client, info, args):
    # The high-level client has no callback. Use the same pypixelcolor 0.5
    # encoder and ACK handling, wrapping only this transfer's GATT writes.
    plan = send_image(args.path, device_info=info, save_slot=args.slot)
    windows = list(plan.windows)
    plan.windows = windows
    total = sum(len(w.data) for w in windows)
    session = client._session
    transport = session._client
    start = monotonic()
    args.progress(stage="Sending", sent=0, total=total, elapsed=0)

    class Meter:
        sent = 0
        last = start

        async def write_gatt_char(self, uuid, chunk, **kwargs):
            if getattr(args, "stop", None) and args.stop.is_set():
                args.cancellable = False
                raise UploadStopped
            await transport.write_gatt_char(uuid, chunk, **kwargs)
            self.sent += len(chunk)
            args.cancellable = self.sent < total
            now = monotonic()
            if self.sent == total or now - self.last >= 0.2:
                self.last = now
                args.progress(
                    stage="Waiting for panel" if self.sent == total else "Sending",
                    sent=self.sent,
                    total=total,
                    elapsed=now - start,
                )

    await send_plan(Meter(), plan, session._ack_mgr)
    args.progress(
        stage="Confirmed", sent=total, total=total, elapsed=monotonic() - start
    )


async def discover(seconds):
    async with asyncio.timeout(seconds + 5):
        return await scan_devices(timeout=seconds)


async def run(args, cfg):
    if args.command == "scan":
        devices = await discover(args.seconds)
        return (
            "\n".join(f"{d.name} ({d.address})" for d in devices)
            or "No LED devices found. Check power and disconnect the phone app."
        )
    if not args.address:
        raise ValueError("Set LED_ADDRESS or use --address after the command")
    if args.command == "upload":
        validate(args.path)
        if not 0 <= args.slot <= 255:
            raise ValueError("Slot must fit one byte")
    if args.command == "show" and not 1 <= args.slot <= 255:
        raise ValueError("Select a numbered slot from 1 to 255")
    if args.command == "orientation" and (
        type(args.orientation) is not int or args.orientation not in range(4)
    ):
        raise ValueError("Orientation must be an integer from 0 to 3")
    level = getattr(args, "level", cfg["brightness"])
    if not 0 <= level <= 100:
        raise ValueError("Brightness must be 0–100")
    async with asyncio.timeout(cfg["timeout"]) as deadline:
        async with AsyncClient(args.address) as client:
            info = client.get_device_info()
            if (
                args.command in ("connect", "upload")
                and (info.width, info.height) != SIZE
            ):
                raise ValueError(f"Unexpected display {info.width}x{info.height}")
            if args.command == "connect":
                return f"Verified {info.width} × {info.height}"
            if args.command == "info":
                return str(info)
            if args.command == "orientation":
                await client.set_orientation(args.orientation)
                return "Orientation command sent. Check the panel."
            if args.command == "show":
                await client.show_slot(args.slot)
                return f"Slot {args.slot} requested. Check the panel for playback."
            if args.command == "upload":
                await client.set_brightness(level)
                # Give the transfer its own budget after discovery and setup.
                deadline.reschedule(
                    asyncio.get_running_loop().time()
                    + cfg.get("upload_timeout", cfg["timeout"])
                )
                if getattr(args, "progress", None):
                    await send_with_progress(client, info, args)
                else:
                    await client.send_image(args.path, save_slot=args.slot)
            elif args.command == "brightness":
                await client.set_brightness(level)
                return f"Brightness command sent ({level}%)."
            elif args.command == "text":
                await client.send_text(args.message)
    return f"{args.command} completed"
