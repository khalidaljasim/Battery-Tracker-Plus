"""One entry, one FFF4 subscription. See audit/EVENT_ROUTES.md."""

import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from .capture import REQUESTS
from .protocol import decrypt_notification, encrypt_command, telemetry


class Session:
    """Dispatch notifications to the current read, including synchronous replies."""

    def __init__(self, client):
        self.client = client
        self.services = client.services
        self.receiver = None
        self.active = False
        self.arrival = asyncio.Event()
        self.live = asyncio.Event()
        self.setup_active = False
        self.version_flag = "unknown"
        self.auth_seen = "none"
        self.profile_seen = False
        self.trace = None
        self.auth_status = None
        self.auth_ready = asyncio.Event()
        self.profile_ready = asyncio.Event()
        self.finals = {}
        self.final_ready = asyncio.Event()
        self.guided_final = False

    @property
    def is_connected(self):
        return self.active and getattr(self.client, "is_connected", True) is not False

    def notify(self, sender, data):
        if not self.active:
            return
        self.arrival.set()
        plain = decrypt_notification(data) if len(data) == 16 else b""
        if plain.startswith(bytes.fromhex("d15502")):
            # Observation alone can never establish permission for setup.
            status = "zero" if plain[3] == 0 else "nonzero"
            if self.auth_seen == "none":
                self.auth_seen = status
            elif self.auth_seen != status:
                self.auth_seen = "mixed"
        if self.setup_active and plain.startswith(bytes.fromhex("d15502")):
            # A negative response wins over a later duplicate success.
            if self.auth_status in (None, 0):
                self.auth_status = plain[3]
            self.auth_ready.set()
            return
        if plain.startswith(bytes.fromhex("d15508")):
            self.profile_seen = True
            if self.setup_active:
                self.profile_ready.set()
                return
        if plain.startswith(bytes.fromhex("d15507")):
            try:
                reading = telemetry(plain)
            except ValueError:
                return
            if reading["voltage_v"] > 0:
                self.live.set()
            # Live packets wake a wait but bypass every payload accumulator.
            return
        if self.receiver is not None:
            self.receiver(sender, data)
        elif len(data) == 16 and len(self.finals) < 4:
            if decrypt_notification(data).startswith(REQUESTS["charging_stage_3"]):
                self.finals.setdefault(bytes(data), datetime.now(UTC).isoformat())
                self.final_ready.set()

    async def start_notify(self, name, receiver):
        if name != "FFF4" or self.receiver is not None or not self.is_connected:
            raise ConnectionError("FFF4 unavailable")
        self.receiver = receiver

    async def stop_notify(self, name):
        self.receiver = None

    async def write_gatt_char(self, char, data, *, response):
        # The app's wait path wakes on any notification. Matching and
        # decoding still belong to the active receiver. Never retry a write
        # exception or a charging stage.
        for _ in range(4):
            if not self.is_connected:
                raise ConnectionError("Tracker disconnected")
            self.arrival.clear()
            await self.client.write_gatt_char(char, data, response=response)
            try:
                await asyncio.wait_for(self.arrival.wait(), 0.99)
                return
            except TimeoutError:
                continue
        raise TimeoutError("No FFF4 notification")

    async def return_to_live(self):
        """Require a fresh, valid measurement before releasing this session."""
        self.live.clear()
        await self.send(bytes.fromhex("d15507"), wait=True)
        await asyncio.wait_for(self.live.wait(), 5)

    async def send(self, command, *, wait=False):
        if not self.is_connected:
            raise ConnectionError("Tracker disconnected")
        char = self.services.get_characteristic("FFF3")
        if char is None or not {"write", "write-without-response"}.intersection(char.properties):
            raise ConnectionError("FFF3 unavailable")
        write = self.write_gatt_char if wait else self.client.write_gatt_char
        async with asyncio.timeout(10):
            if await write(char, encrypt_command(command), response="write" in char.properties) is False:
                raise ConnectionError("Tracker write rejected")


@asynccontextmanager
async def connected(manager, *, trace=None):
    async with manager.connect() as client:
        link = Session(client)
        link.trace = trace
        if trace is not None:
            trace["stage"] = "subscribe"
        await asyncio.wait_for(client.start_notify("FFF4", link.notify), 10)
        link.active = True
        try:
            # Require the version response before yielding to any operation.
            version = asyncio.Event()

            def on_version(sender, data):
                if len(data) == 16 and decrypt_notification(data).startswith(REQUESTS["version"]):
                    if not version.is_set():
                        link.version_flag = "zero" if decrypt_notification(data)[5] == 0 else "nonzero"
                    version.set()
                elif len(data) == 16 and len(link.finals) < 4 and decrypt_notification(data).startswith(REQUESTS["charging_stage_3"]):
                    link.finals.setdefault(bytes(data), datetime.now(UTC).isoformat())

            link.receiver = on_version
            if trace is not None:
                trace["stage"] = "version"
            await link.send(REQUESTS["version"], wait=True)
            await asyncio.wait_for(version.wait(), 5)
            link.receiver = None
            yield link
        finally:
            link.active = False
            manager.startup.last_session = {
                "finished_at": datetime.now(UTC).isoformat(),
                "version_byte_5": link.version_flag,
                "authorization_status_seen": link.auth_seen,
            }
            if trace is not None:
                trace.update(version_byte_5=link.version_flag,
                             authorization_status_seen=link.auth_seen,
                             profile_header_seen=link.profile_seen)
            link.receiver = None
            try:
                await asyncio.wait_for(client.stop_notify("FFF4"), 10)
            finally:
                if link.finals:
                    await manager.receive_charge_locked(link.finals, guided=link.guided_final)
