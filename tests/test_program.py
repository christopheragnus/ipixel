from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from pypixelcolor.lib.transport.ack_manager import AckManager

from led_matrix import program, studio
from led_matrix.renderer import render


@pytest.mark.parametrize("numbers", [[], [1, 1], [0], [101], [True], [-1]])
def test_invalid(numbers):
    with pytest.raises(ValueError):
        program.list_command(numbers)


@pytest.mark.parametrize("accepted", [True, False])
def test_program(tmp_path, monkeypatch, accepted):
    monkeypatch.chdir(tmp_path)
    entries = [
        {"slot": n, "name": name} for n, name in [(1, "heartbeat"), (2, "cityscape")]
    ]
    for item in entries:
        render(item["name"], item["name"], 10, 3, 1)
    entries[1]["repeats"] = 3
    client = MagicMock()
    client.__aenter__.return_value = client
    client.get_device_info.return_value = SimpleNamespace(width=96, height=16)
    monkeypatch.setattr(program, "AsyncClient", lambda address: client)
    transport = client._session._client
    transport.stop_notify = AsyncMock()
    transport.start_notify = AsyncMock()
    client._session._ack_mgr = AckManager()
    messages = []
    buf = bytearray()
    lengths = {}

    async def write(uuid, chunk, *, response):
        assert response
        buf.extend(chunk)
        if len(buf) < int.from_bytes(buf[:2], "little"):
            return
        messages.append(bytes(buf))
        if len(messages) == 1:
            assert buf == bytes.fromhex("0800088002000102")
            code = int(accepted)
        else:
            assert buf[2:4] == b"\x03\x00"
            slot = buf[14]
            lengths[slot] = lengths.get(slot, 0) + len(buf) - 15
            code = 3 if lengths[slot] == int.from_bytes(buf[5:9], "little") else 1
        transport.start_notify.call_args.args[1](
            None, bytes([5, 0, buf[2], buf[3], code])
        )
        buf.clear()

    transport.write_gatt_char = write
    events = []

    def send():
        return studio.action(
            "program",
            {"entries": entries, "confirmed": True},
            {"timeout": 2, "address": "mock"},
            progress=lambda **kw: events.append(kw),
        )

    if accepted:
        for invalid in (0, True, 1.5, 51):
            entries[1]["repeats"] = invalid
            with pytest.raises(ValueError, match="Slot 2"):
                send()
        client.__aenter__.assert_not_called()
        entries[1]["repeats"] = 3
        send()
        for slot, name, plays in [(1, "heartbeat", 1), (2, "cityscape", 3)]:
            payload = b"".join(m[15:] for m in messages[1:] if m[14] == slot)
            original = studio.read_frames(studio.artwork(name))
            assert studio.read_frames(BytesIO(payload)) == {
                key: values * plays for key, values in original.items()
            }
        assert [m[14] for m in messages[1:]] == [1] + [2] * (len(messages) - 2)
        assert len(messages) > 3
        assert events[-1]["stage"] == "Confirmed"
        assert events[-1]["sent"] == events[-1]["total"]
        assert studio.slots("mock")["2"]["label"] == "cityscape"
    else:
        with pytest.raises(RuntimeError):
            send()
        assert len(messages) == 1
        assert not studio.slots("mock")
    client.__aexit__.assert_awaited_once()
