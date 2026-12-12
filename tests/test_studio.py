import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image

from led_matrix import bluetooth
from led_matrix.renderer import EFFECTS, render
from led_matrix.validator import validate


@pytest.fixture(autouse=True)
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


@pytest.mark.parametrize("effect", EFFECTS)
def test_loop(effect):
    path, m = render(effect, effect, 10, 5, 10)
    assert m["frames"] == 50 and m["duration_ms"] == 5000
    assert len(list(path.parent.glob("*.png"))) == 50
    assert Image.open(f"previews/{effect}/preview.gif").size == (960, 160)
    assert Image.open(f"previews/{effect}/sheet.png").height > 0
    assert EFFECTS[effect](0).tobytes() == EFFECTS[effect](1).tobytes()


def test_import():
    Image.new("RGB", (8, 8), "red").save("a.png")
    for e in ("sprite", "import"):
        path, m = render(e, e, 10, 1, 2, "a.png")
        assert m["duration_ms"] == 1000
        assert validate(path)["frames"] == (10 if e == "sprite" else 1)


@pytest.fixture
def panel(monkeypatch):
    client = MagicMock()
    client.__aenter__.return_value = client
    client.get_device_info.return_value = SimpleNamespace(width=96, height=16)
    client.send_image = AsyncMock()
    client.set_brightness = AsyncMock()
    monkeypatch.setattr(bluetooth, "AsyncClient", lambda address: client)
    path, _ = render("probe", "probe", 10, 1, 1)
    args = SimpleNamespace(command="upload", address="test", slot=1, path=path)
    return client, args


def run(args, timeout=1):
    return asyncio.run(bluetooth.run(args, {"timeout": timeout, "brightness": 30}))


def test_select_panel(panel, monkeypatch):
    from led_matrix.studio import action

    client, _ = panel
    cfg = {"address": "old", "brightness": 30, "timeout": 1}
    devices = [
        SimpleNamespace(address="new", name="LED_BLE_123"),
        SimpleNamespace(address="tv", name="Living room OLED"),
    ]
    monkeypatch.setattr(bluetooth, "scan_devices", AsyncMock(return_value=devices))
    assert action("scan", {}, cfg)["devices"] == {"new": "LED_BLE_123"}
    cfg["sent_levels"] = {"old": 45}
    with pytest.raises(ValueError, match="Scan again"):
        action("connect", {"address": "tv"}, cfg)
    client.get_device_info.return_value.width = 64
    with pytest.raises(ValueError, match="64x16"):
        action("connect", {"address": "new"}, cfg)
    assert cfg["address"] == "old"
    client.get_device_info.return_value.width = 96
    selected = action("connect", {"address": "new"}, cfg)
    assert selected["address"] == "new"
    assert selected["lastBrightness"] is None
    assert action("library", {}, cfg)["address"] == "new"
    with pytest.raises(ValueError, match="another tab"):
        action("brightness", {"expectedAddress": "old", "brightness": 10}, cfg)
    client.set_brightness.assert_not_called()
    client.send_image.assert_not_called()


def test_send(panel):
    client, args = panel
    run(args)
    client.set_brightness.assert_awaited_once_with(30)
    client.send_image.assert_awaited_once_with(args.path, save_slot=1)
    client.__aexit__.assert_awaited_once()


def test_reject(panel):
    client, args = panel
    client.get_device_info.return_value.width = 64
    with pytest.raises(ValueError):
        run(args)
    client.set_brightness.assert_not_called()
    Image.new("RGB", (16, 16)).save(args.path)
    with pytest.raises(ValueError):
        run(args)
    client.send_image.assert_not_called()


@pytest.mark.parametrize("failure", [ConnectionError, TimeoutError])
def test_disconnect(panel, failure):
    client, args = panel

    async def fail(*a, **kw):
        if failure == TimeoutError:
            await asyncio.sleep(2)
        raise ConnectionError

    client.send_image.side_effect = fail
    with pytest.raises(failure):
        run(args, 0.05)
    client.__aexit__.assert_awaited_once()


def test_show_slot(panel):
    client, args = panel
    args.command = "show"
    client.show_slot = AsyncMock()
    run(args)
    client.show_slot.assert_awaited_once_with(1)
    client.send_image.assert_not_called()
    args.slot = 0
    with pytest.raises(ValueError):
        run(args)


@pytest.mark.parametrize("level", [0, 42, 100])
def test_studio_brightness(panel, level):
    from led_matrix.studio import action

    client, _ = panel
    cfg = {"address": "test", "brightness": 30, "timeout": 1}
    result = action("brightness", {"brightness": level}, cfg)
    assert result["lastBrightness"] == level
    assert action("library", {}, cfg)["lastBrightness"] == level
    assert f"({level}%)" in result["message"]
    client.set_brightness.assert_awaited_once_with(level)
    client.send_image.assert_not_called()
    client.show_slot.assert_not_called()
    client.set_orientation.assert_not_called()
    assert action("library", {}, cfg)["brightness"] == level


@pytest.mark.parametrize("level", [None, True, 12.5, -1, 101])
def test_invalid_studio_brightness(panel, level):
    from led_matrix.studio import action

    client, _ = panel
    cfg = {"address": "test", "brightness": 30, "timeout": 1}
    with pytest.raises(ValueError, match="Brightness"):
        action("brightness", {"brightness": level}, cfg)
    client.__aenter__.assert_not_called()
    assert cfg["brightness"] == 30


def test_brightness_disconnect(panel):
    from led_matrix.studio import action

    client, _ = panel
    client.set_brightness.side_effect = ConnectionError
    cfg = {"address": "test", "brightness": 30, "timeout": 1}
    with pytest.raises(ConnectionError):
        action("brightness", {"brightness": 100}, cfg)
    assert cfg["brightness"] == 30


@pytest.mark.parametrize("mode", range(4))
def test_studio_orientation(panel, mode):
    from led_matrix.studio import action

    client, _ = panel
    client.set_orientation = AsyncMock()
    cfg = {"address": "test", "brightness": 30, "timeout": 1}
    result = action("orientation", {"orientation": mode}, cfg)
    assert "Orientation command sent" in result["message"]
    client.set_orientation.assert_awaited_once_with(mode)
    client.set_brightness.assert_not_called()
    client.send_image.assert_not_called()
    client.show_slot.assert_not_called()


@pytest.mark.parametrize("mode", [None, -1, 4, True, "1", 1.5])
def test_invalid_orientation(panel, mode):
    from led_matrix.studio import action

    client, _ = panel
    cfg = {"address": "test", "brightness": 30, "timeout": 1}
    with pytest.raises(ValueError, match="Orientation"):
        action("orientation", {"orientation": mode}, cfg)
    client.__aenter__.assert_not_called()


def test_nativity_scroll():
    scene = EFFECTS["nativity"]

    def lettering(frame):
        assert frame.crop((26, 7, 96, 8)).getcolors() == [(70, (5, 8, 34))]
        return frame.crop((26, 0, 96, 7))

    from led_matrix.effects.nativity import PHRASES, ribbon

    assert (
        " ".join(PHRASES)
        == "May the birth of the one true God, Jesus Christ, bestow peace and grace to all"
    )
    count = ribbon().width
    previous = lettering(scene((count - 1) / count))
    assert previous.getbbox()
    for i in range(count):
        current = lettering(scene(i / count))
        assert previous.crop((1, 0, 70, 7)) == current.crop((0, 0, 69, 7))
        previous = current


@pytest.mark.parametrize("failure", [False, True])
def test_live_progress(panel, failure):
    from pypixelcolor.lib.transport.ack_manager import AckManager

    client, args = panel
    events = []
    args.path, _ = render("cityscape", "city", 10, 3, 1)
    args.progress = lambda **event: events.append(event)
    ack = AckManager()
    client._session._ack_mgr = ack
    written = 0

    async def write(uuid, chunk, *, response):
        nonlocal written
        assert response
        if failure and written:
            raise ConnectionError
        written += len(chunk)
        ack.window_event.set()
        if written == events[0]["total"]:
            ack.all_event.set()

    client._session._client.write_gatt_char = write
    if failure:
        with pytest.raises(ConnectionError):
            run(args)
        assert all(e["stage"] == "Sending" and e["sent"] <= written for e in events)
    else:
        run(args)
        assert events[0]["sent"] == 0
        assert events[-2]["stage"] == "Waiting for panel"
        assert events[-1]["stage"] == "Confirmed"
        assert events[-1]["sent"] == events[-1]["total"] == written > 12288


def test_stop_in_flight(panel):
    import threading

    from led_matrix import studio

    client, args = panel
    stop = threading.Event()
    args.stop = stop
    args.cancellable = True
    args.progress = MagicMock()

    async def blocked(*a, **kw):
        stop.set()
        await asyncio.sleep(5)

    client._session._client.write_gatt_char = AsyncMock(side_effect=blocked)
    with pytest.raises(bluetooth.UploadStopped):
        asyncio.run(studio.run_device(args, {"brightness": 30, "timeout": 1}, stop))
    client.__aexit__.assert_awaited_once()
    client._session._client.write_gatt_char.assert_awaited_once()
