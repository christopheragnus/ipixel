from io import BytesIO
from unittest.mock import AsyncMock

import pytest
from PIL import Image

from led_matrix import studio
from led_matrix.validator import validate


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = BytesIO()
    Image.new("RGB", (10, 10), "blue").save(src, "PNG")
    data = studio.action(
        "import", {"file": studio.encode(src.getvalue()), "mode": "stretch"}, {}
    )
    return {"name": "sample", **data}


def test_single_frame(project):
    studio.action("save", project, {"scale": 2})
    assert studio.action("load", project, {})["frames"] == project["frames"]
    with pytest.raises(ValueError, match="already used"):
        studio.action("save", project, {})
    with pytest.raises(ValueError):
        studio.artwork("../outside")


def test_send(project, monkeypatch):
    project["frames"].append(studio.encode(bytes(4608)))
    project.update(delays=[80, 120], slot=2, brightness=25)

    async def send(args, cfg):
        assert args.level == 25 and args.slot == 2
        assert args.address == "panel"
        assert validate(args.path)["duration_ms"] == 200
        return "sent"

    mock = AsyncMock(side_effect=send)
    monkeypatch.setattr(studio.bluetooth, "run", mock)
    assert (
        studio.action("upload", project, {"address": "panel", "brightness": 30})[
            "message"
        ]
        == "sent"
    )
    mock.assert_awaited_once()
    assert studio.slots("panel")["2"]["label"] == "sample"
    assert not studio.slots("other")


def test_slot_history(project, monkeypatch):
    cfg = {"address": "panel", "brightness": 30}
    mock = AsyncMock(return_value="ok")
    monkeypatch.setattr(studio.bluetooth, "run", mock)
    studio.action("upload", project, cfg)
    assert studio.action("slots", {}, cfg) == {}
    project["slot"] = 4
    mock.side_effect = ConnectionError
    with pytest.raises(ConnectionError):
        studio.action("upload", project, cfg)
    assert studio.action("slots", {}, cfg) == {}
    assert (
        studio.action("note", {"slot": 4, "label": "Empty"}, cfg)["4"]["source"]
        == "Manual"
    )
    assert studio.action("note", {"slot": 4, "label": ""}, cfg) == {}


def test_stop_is_scoped(project, monkeypatch):
    import threading

    stop = threading.Event()
    monkeypatch.setitem(studio.transfers, "active", stop)
    studio.action("stop", {"id": "old"}, {})
    assert not stop.is_set()
    studio.action("stop", {"id": "active"}, {})
    project["slot"] = 3
    with pytest.raises(studio.bluetooth.UploadStopped):
        studio.action(
            "upload", project, {"address": "panel", "brightness": 30}, stop=stop
        )
    assert not studio.slots("panel")
    assert not studio.lock.locked()
