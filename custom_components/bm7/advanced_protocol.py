"""Experimental offline decoders; no Bluetooth operations or writes.

Field layouts derived from static Android bytecode inspection. Advanced
responses have not yet been captured from physical hardware.
"""
from dataclasses import dataclass
from Crypto.Cipher import AES

@dataclass(frozen=True)
class HistoryMeasurement:
    voltage: float
    soc: int
    temperature: int
    flags: int

@dataclass(frozen=True)
class CrankingHeader:
    status: int
    voltage: float
    duration_raw: int
    timestamp_raw: int

@dataclass(frozen=True)
class ChargingResult:
    status: int
    no_load_voltage: float
    load_voltage: float
    ripple_raw: int

def decrypt_blocks(data: bytes, key: bytes) -> bytes:
    """Decrypt each independent 16-byte notification block."""
    if not data or len(data) % 16:
        raise ValueError("Incomplete AES block")
    return b"".join(
        AES.new(key, AES.MODE_CBC, bytes(16)).decrypt(data[i:i+16])
        for i in range(0, len(data), 16)
    )

def decode_history_measurement(record: bytes) -> HistoryMeasurement:
    """Decode an already classified measurement, not arbitrary stream records."""
    if len(record) != 4 or not any(record):
        raise ValueError("Invalid measurement")
    if record[:3] in (bytes.fromhex("fefefe"), bytes.fromhex("fffffe"), bytes.fromhex("fffefe")):
        raise ValueError("Control marker")
    value = int.from_bytes(record, "big")
    voltage = (value >> 20) / 100
    soc = (value >> 12) & 255
    temp = (value >> 4) & 255
    flags = value & 15
    if soc > 100:
        raise ValueError("Invalid state of charge")
    return HistoryMeasurement(voltage, soc, -temp if flags & 8 else temp, flags)

def decode_cranking_header(packet: bytes) -> CrankingHeader:
    if len(packet) < 12 or packet[:3] != bytes.fromhex("d15503") or packet[3] == 255:
        raise ValueError("Invalid cranking header")
    return CrankingHeader(packet[3], int.from_bytes(packet[4:6], "big") / 100,
                          int.from_bytes(packet[6:8], "big"),
                          int.from_bytes(packet[8:12], "big"))

def decode_charging_result(packet: bytes) -> ChargingResult:
    if len(packet) < 11 or packet[:4] != bytes.fromhex("d1550403"):
        raise ValueError("Invalid charging response")
    return ChargingResult(packet[4], int.from_bytes(packet[5:7], "big") / 100,
                          int.from_bytes(packet[7:9], "big") / 100,
                          int.from_bytes(packet[9:11], "big"))

def decode_cranking_curve(payload_hex: str) -> tuple[float, ...]:
    """Decode already extracted 12-bit curve values, excluding control markers."""
    if not payload_hex or len(payload_hex) % 3:
        raise ValueError("Incomplete curve sample")
    values = tuple(int(payload_hex[i:i+3], 16) for i in range(0, len(payload_hex), 3))
    if any(value == 0xfff for value in values):
        raise ValueError("Unclassified curve control value")
    return tuple(value / 100 for value in values if value != 0)
