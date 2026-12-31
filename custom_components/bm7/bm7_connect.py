"""This module implements communication with BM7 device."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
import logging
from enum import Enum
from typing import Optional
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from bleak.backends.characteristic import BleakGATTCharacteristic
from bleak.backends.scanner import AdvertisementData
from .advanced_toolkit.protocol import decrypt_notification, encrypt_command

from habluetooth import BaseHaScanner, BluetoothScannerDevice
from homeassistant.core import HomeAssistant
from homeassistant.components.bluetooth import async_scanner_devices_by_address

from .const import (
    CHARACTERISTIC_UUID_NOTIFY,
    CHARACTERISTIC_UUID_WRITE,
    BLEAK_CLIENT_TIMEOUT,
    GATT_DATA_REALTIME,
    GATT_NOTIFY_REALTIME_PREFIX,
    GATT_NOTIFY_VERSION_PREFIX,
)

_LOGGER = logging.getLogger(__name__)


class BM7RealTimeState(Enum):
    """Enumeration for BM7 device status."""

    BatteryOk = 0
    LowVoltage = 1
    Charging = 2


@dataclass
class BM7RealTimeData:
    """Class to store the real-time data read from the BM7 device."""

    Voltage: float = 0.0  # Battery voltage in V
    Temperature: int = 0  # Temperature in °C
    Percent: int = 0  # Percentage of power in %
    RapidAcceleration: int = 0
    RapidDeceleration: int = 0
    State: BM7RealTimeState = BM7RealTimeState.BatteryOk  # Status of the battery

    def __init__(self, data: str):
        """Initialize BM7ReadTimeData from a hex string."""
        if len(data) != 32 or not data.startswith(GATT_NOTIFY_REALTIME_PREFIX):
            raise ValueError("Invalid realtime packet")
        self.Voltage = int(data[14:18], 16) / 100
        temperature_sign = int(data[6:8], 16)
        self.Temperature = int(data[8:10], 16)
        if temperature_sign == 1:
            self.Temperature = -self.Temperature
        self.Percent = int(data[12:14], 16)
        if self.Percent > 100 or temperature_sign not in (0, 1):
            raise ValueError("Invalid realtime measurement")
        self.RapidAcceleration = int(data[18:22], 16)
        self.RapidDeceleration = int(data[22:26], 16)
        self.State = int(data[10:12], 16)


@dataclass
class BM7Firmware:
    """Class to store the firmware version of the BM7 device."""

    Version: str = None

    def __init__(self, data: str):
        """Initialize BM7Firmware with version data."""
        self.Version = data


@dataclass
class BM7Advertisement:
    """Class to store the advertisement data of the BM7 device."""

    RSSI: int = None
    Scanner: str = None

    def __init__(
        self,
        advertisement_data: Optional[AdvertisementData],
        ha_scanner: Optional[BaseHaScanner],
    ):
        """Initialize BM7Advertisement with advertisement data."""
        self.LocalName = getattr(advertisement_data, 'local_name', None)
        self.RSSI = advertisement_data.rssi if advertisement_data else None
        self.Scanner = ha_scanner.name if ha_scanner else None


@dataclass
class BM7Data:
    """Class to store all data read from the BM7 device."""

    Firmware: Optional[BM7Firmware] = None
    RealTime: Optional[BM7RealTimeData] = None
    Advertisement: Optional[BM7Advertisement] = None

    def __init__(
        self,
        advertisement_data: Optional[AdvertisementData],
        ha_scanner: Optional[BaseHaScanner],
    ):
        """Initialize BM7Data with advertisement data."""
        self.Advertisement = BM7Advertisement(advertisement_data, ha_scanner)


class BM7DeviceError(RuntimeError): ...


def poll_error(stage, exc, scanner=0):
    """Expose only known exception classes and standard BlueZ codes."""
    chain = []
    for _ in range(4):
        if exc is None:
            break
        name = type(exc).__name__
        if name not in {
            "BleakError",
            "BleakDBusError",
            "BleakDeviceNotFoundError",
            "BleakCharacteristicNotFoundError",
            "BleakNotFoundError",
            "BleakConnectionError",
            "BleakAbortedError",
            "BleakOutOfConnectionSlotsError",
            "TimeoutError",
            "ConnectionError",
            "ConnectionResetError",
            "OSError",
            "ValueError",
            "RuntimeError",
            "BM7DeviceError",
            "EOFError",
        }:
            name = "OtherError"
        code = getattr(exc, "dbus_error", None)
        if code in (
            "org.bluez.Error.InProgress",
            "org.bluez.Error.NotConnected",
            "org.bluez.Error.Failed",
            "org.bluez.Error.NotPermitted",
            "org.bluez.Error.NotSupported",
            "org.bluez.Error.NotReady",
            "org.freedesktop.DBus.Error.NoReply",
        ):
            name += " " + code.rsplit(".", 1)[1]
        chain.append(name)
        exc = exc.__cause__ or (None if exc.__suppress_context__ else exc.__context__)
    return {"stage": stage, "error": " / ".join(chain), "scanner": scanner}


class BM7Connector:
    """Class to manage the connection to the BM7 device."""

    def __init__(
        self,
        hass: HomeAssistant,
        address: str
    ):
        """Initialize the BM7Connector with either a HASS or a BLE Device."""
        self.charge_finals = {}
        self.errors = []
        self.stage = "discovery"
        self.rank = 0
        self.hass = hass
        self._address: str = address
        self._scanners: list[BluetoothScannerDevice] = None
        self._data: BM7Data = None
        _LOGGER.debug("Get device BM7 at %s from HASS", self._address)
        self._scanners: list[BluetoothScannerDevice] = async_scanner_devices_by_address(
                hass,
                self._address,
                connectable=True
        )
        if not self._scanners:
            raise BM7DeviceError(f"Bluetooth device {self._address} not found")
        self._scanners.sort(key=lambda scanner: scanner.advertisement.rssi, reverse=True)
        _LOGGER.debug("Device BM7 at %s is seen by scanners %s",
            self._address,
            [
                {
                    "scanner": scanner.scanner.name,
                    "rssi": scanner.advertisement.rssi,
                }
                for scanner in self._scanners
            ],
        )

    def _decrypt(self, data: bytearray) -> bytes:
        """Decrypt the received data using AES."""
        return decrypt_notification(data)

    def _encrypt(self, data: bytearray) -> bytes:
        """Encrypt a single live request using the shared block codec."""
        return encrypt_command(data)

    async def _notify_callback(
            self,
            sender: BleakGATTCharacteristic,
            data: bytearray
    ):
        """Callback function to handle notifications from the BM7 device."""
        self._decode_notification(self._data, data)

    def _decode_notification(self, target: BM7Data, data: bytearray) -> None:
        if len(data) != 16:
            return
        message = self._decrypt(data).hex()
        if message == "d15507ff" + "00" * 12:
            _LOGGER.debug("Ignoring observed startup sentinel")
            return
        _LOGGER.debug("Received data from BM7 at %s: %s", self._address, message)
        if message.startswith(GATT_NOTIFY_REALTIME_PREFIX):
            try:
                target.RealTime = BM7RealTimeData(message)
            except ValueError:
                _LOGGER.debug("Ignoring invalid realtime packet")
                return
            _LOGGER.debug(
                "Decoded real-time data from BM7 at %s: %s",
                self._address,
                target.RealTime,
            )
        elif message.startswith(GATT_NOTIFY_VERSION_PREFIX):
            target.Firmware = BM7Firmware(message)
            _LOGGER.debug(
                "Decoded firmware version from BM7 at %s: %s",
                self._address,
                target.Firmware,
            )

    @asynccontextmanager
    async def _cleanup(self, stage, action):
        """Attempt bounded cleanup without replacing a primary error or cancellation."""
        try:
            yield
        except BaseException as primary:
            if isinstance(primary, asyncio.CancelledError) and not self.errors:
                # The enclosing session can translate cancellation to its deadline.
                self.errors.append(poll_error(self.stage, TimeoutError(), self.rank))
            if isinstance(primary, Exception) and not self.errors:
                self.errors.append(poll_error(self.stage, primary, self.rank))
            try:
                await asyncio.wait_for(action(), BLEAK_CLIENT_TIMEOUT)
            except Exception as secondary:
                self.errors.append(poll_error(stage, secondary, self.rank))
            raise
        else:
            self.stage = stage
            await asyncio.wait_for(action(), BLEAK_CLIENT_TIMEOUT)

    async def get_data(self) -> BM7Data:
        """One bounded pass over current scanners, retaining only safe diagnostics."""
        attempts = []
        last = None
        for self.rank, scanner in enumerate(self._scanners, 1):
            self.errors = []
            self.stage = "connect"
            report = getattr(self, "link_changed", lambda *args: None)
            try:
                report("connecting")
                target = BM7Data(scanner.advertisement, scanner.scanner)
                session = {
                    "client": None,
                    "lost": asyncio.Event(),
                    "wake": asyncio.Event(),
                }

                def disconnected(client, current=session):
                    if current["client"] is not client:
                        return
                    current["lost"].set()
                    current["wake"].set()
                    if callback := getattr(self, "link_lost", None):
                        callback(client)

                client = await establish_connection(
                    BleakClientWithServiceCache,
                    scanner.ble_device,
                    self._address,
                    max_attempts=2,
                    disconnected_callback=disconnected,
                )

                session["client"] = client

                async def disconnect():
                    report("disconnecting")
                    await client.disconnect()
                    report("idle")

                async with self._cleanup("disconnect", disconnect):
                    if getattr(client, "is_connected", True) is False:
                        raise ConnectionError("Link lost during connection")
                    report("connected", client)
                    await self._request_live(client, target, session)
                self.errors = attempts
                return target
            except Exception as exc:
                last = exc
                attempts.extend(self.errors or [poll_error(self.stage, exc, self.rank)])
        self.errors = attempts
        raise BM7DeviceError("No scanner returned telemetry") from last

    async def _request_live(self, client, target: BM7Data, session) -> None:
        """Own the callback and request window for exactly one connection."""
        received = session["wake"]
        lost = session["lost"]
        accepting = False
        rejected = False
        # Bleak calls sync handlers directly. Some transports await the result.
        completed = asyncio.get_running_loop().create_future()
        completed.set_result(None)

        def notify(sender, data):
            nonlocal rejected
            # Check at delivery, before any task scheduling can shift the window.
            if accepting and not lost.is_set() and len(data) == 16:
                # A final charging notification is independent of D15507.
                # Never let it wake the poll or count as failed telemetry.
                if self._decrypt(data).startswith(bytes.fromhex("d1550403")):
                    if len(self.charge_finals) < 4:
                        self.charge_finals.setdefault(bytes(data), datetime.now(UTC).isoformat())
                    return completed
            if accepting and not received.is_set():
                if not lost.is_set():
                    self._decode_notification(target, data)
                    if target.RealTime is None:
                        rejected = True
                        if self.stage == "wait":
                            self.stage = "validation"
                if target.RealTime is not None:
                    received.set()
            return completed

        self.stage = "subscribe"
        await asyncio.wait_for(
            client.start_notify(CHARACTERISTIC_UUID_NOTIFY, notify),
            timeout=BLEAK_CLIENT_TIMEOUT,
        )
        async with self._cleanup(
            "unsubscribe", lambda: client.stop_notify(CHARACTERISTIC_UUID_NOTIFY)
        ):
            self.stage = "services"
            characteristic = client.services.get_characteristic(
                CHARACTERISTIC_UUID_WRITE
            )
            if characteristic is None:
                raise BM7DeviceError("Missing write characteristic")
            properties = characteristic.properties
            if "write-without-response" in properties:
                response = False
            elif "write" in properties:
                response = True
            else:
                raise BM7DeviceError("No supported write method")
            self.stage = "write"
            if lost.is_set():
                raise ConnectionError("Link lost before request")
            request = self._encrypt(bytearray.fromhex(GATT_DATA_REALTIME))
            try:
                async with asyncio.timeout(BLEAK_CLIENT_TIMEOUT):
                    accepting = True
                    await client.write_gatt_char(
                        characteristic, request, response=response
                    )
                self.stage = "validation" if rejected else "wait"
                async with asyncio.timeout(BLEAK_CLIENT_TIMEOUT):
                    await received.wait()
                if target.RealTime is None:
                    raise ConnectionError("Disconnected before telemetry")
            finally:
                accepting = False
