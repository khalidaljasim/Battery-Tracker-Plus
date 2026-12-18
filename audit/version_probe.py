"""Offline D15501 checks with the saved constant and existing fake transports."""

import asyncio
import runpy
import struct
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock, patch

root = Path(__file__).resolve().parents[1]
source, stage = map(Path, sys.argv[1:])
legacy = root / "experimental/advanced_candidate"
# Use the staged implementation and the legacy fixture's store helper.
package = ModuleType("btr_dev")
package.__path__ = [
    str(stage / "custom_components/bm7/advanced_toolkit"),
    str(legacy / "btr_dev"),
]
sys.modules["btr_dev"] = package
sys.path.insert(0, str(legacy / "tests"))
from btr_dev import capture, configuration, manager, metrics, protocol
from test_local import FakeClient, encode_blocks
from test_manager import Store

for module in (capture, configuration, manager, metrics, protocol):
    assert Path(module.__file__).resolve().is_relative_to(stage.resolve())
fixture = runpy.run_path(str(root / "tests/test_antigravity_protocol.py"))
connector = fixture["M"]
with (source / "apk-audit/classes.dex").open("rb") as dex:
    dex.seek(0x4129DC + 16 + 2 * 0x58)
    assert struct.unpack("<HHI", dex.read(8)) == (0x300, 1, 3)
    command = dex.read(3)
assert command == capture.capture_request("version") == bytes.fromhex("d15501")
raw = bytes.fromhex("d1550102010025") + bytes(9)
frame = encode_blocks(raw)


async def run():
    production = object.__new__(connector.BM7Connector)
    production._address = "synthetic"
    production._data = connector.BM7Data(None, None)
    assert production._encrypt(command.ljust(16, b"\0")) == protocol.encrypt_command(
        command
    )
    for invalid in (frame[:-1], frame * 2):
        await production._notify_callback(None, invalid)
        assert production._data.Firmware is None
    await production._notify_callback(None, frame)
    assert production._data.Firmware.Version == raw.hex()
    assert production._data.RealTime is None

    for invalid in (raw[:-1], raw * 2, bytes(16)):
        try:
            protocol.version_response(invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid version accepted")

    client = FakeClient([encode_blocks(bytes.fromhex(fixture["PACKET"])), frame])

    @asynccontextmanager
    async def connect():
        yield client

    store = Store()
    m = manager.AdvancedManager(asyncio.Lock(), connect, store)
    result = await m.run("version", enable=True, timeout=0.2)
    assert client.operations == ["subscribe", ("write", command, True), "unsubscribe"]
    assert result["report"]["decoded"] == {
        "version_candidate": "2.1",
        "version_response_raw_hex": raw.hex(),
    }
    restored = manager.AdvancedManager(asyncio.Lock(), connect, store)
    await restored.load()
    assert metrics.metric(restored, "firmware_version_candidate") == "2.1"

    # Characterize the current stage. A joined frame must not erase good evidence.
    client.frames = [frame * 2]
    joined = await restored.run("version", enable=True, timeout=0.2)
    after = manager.AdvancedManager(asyncio.Lock(), connect, store)
    await after.load()
    retained = [
        metrics.metric(x, "firmware_version_candidate") for x in (restored, after)
    ]
    print(
        "Joined notification:",
        joined.get("decode_error"),
        "in memory and after reload:",
        retained,
    )

    assert joined.get("decode_error") == "ValueError"
    assert after.latest["version"]["capture"]["frames_hex"]
    assert after.latest["version"].get("decode_error") == "ValueError"
    separate = manager.AdvancedManager(asyncio.Lock(), connect, Store())
    await separate.load()
    assert metrics.metric(separate, "firmware_version_candidate") is None
    client.frames = [frame[:-1]]
    await after.run("version", enable=True, timeout=0.05)
    again = manager.AdvancedManager(asyncio.Lock(), connect, store)
    await again.load()
    assert metrics.metric(again, "firmware_version_candidate") == "2.1"

    # Supply only synthetic capture results. Stop at a mocked submission boundary.
    for major, minor, eligible in [(1, 6, False), (1, 7, True), (2, 10, False)]:
        payload = (command + bytes([major, minor])).ljust(16, b"\0")
        response = {
            "outcome": "response_candidate",
            "candidate_payload_hex": payload.hex(),
        }
        with (
            patch.object(
                configuration, "capture_session", AsyncMock(return_value=response)
            ) as read,
            patch.object(
                configuration,
                "submit_configuration",
                AsyncMock(
                    return_value={
                        "packets_attempted": 0,
                        "configuration_submitted": False,
                    }
                ),
            ) as submit,
        ):
            result = await configuration.configuration_transaction(
                connect, AsyncMock(return_value={"profile": 0x21}), [bytes(4)], 0x21
            )
            read.assert_awaited_once_with(
                client, "version", explicitly_enabled=True, timeout=10
            )
            assert submit.await_count == int(eligible)
            if not eligible:
                assert result["outcome"] == "firmware_ui_gate_not_met"
    print("Version framing, raw isolation, capture, restore and gate checks passed")
    assert retained == ["2.1", "2.1"], (
        "Joined notification displaced last decoded firmware"
    )


asyncio.run(run())
