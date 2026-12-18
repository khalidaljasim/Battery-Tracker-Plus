"""Offline BTR-3 protocol helpers from Battery Tracker Plus 1.4.4 static audit.
No Bluetooth or network access. Offsets are zero-based. No configuration commands.
"""

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

KEY = bytes.fromhex("6c656167656e64fffe30313030303040")
IV = bytes(16)


def encrypt_command(payload):
    if not payload or (len(payload) > 16 and len(payload) % 16):
        raise ValueError("Unsupported command length")
    ctx = Cipher(algorithms.AES(KEY), modes.CBC(IV)).encryptor()
    return ctx.update(payload.ljust(16, b"\0")) + ctx.finalize()


def decrypt_notification(data):
    if not data or len(data) % 16:
        raise ValueError("Notification must contain complete AES blocks")
    result = []
    for i in range(0, len(data), 16):
        ctx = Cipher(algorithms.AES(KEY), modes.CBC(IV)).decryptor()
        result.append(ctx.update(data[i : i + 16]) + ctx.finalize())
    return b"".join(result)


def uint(data):
    return int.from_bytes(data, "big")


def motion_fields(a, b):
    """Preserve wire order and separately label APK max/min presentation."""
    if any(type(v) is not int or not 0 <= v <= 65535 for v in (a, b)):
        raise ValueError("Invalid motion word")
    return dict(
        motion_a_raw=a, motion_b_raw=b, rapid_acce=max(a, b), rapid_dece=min(a, b)
    )


def telemetry(p):
    if (
        len(p) != 16
        or p[:3] != bytes.fromhex("D15507")
        or p[3] not in (0, 1)
        or p[6] > 100
    ):
        raise ValueError("Not a real-time measurement")
    a, b = uint(p[9:11]), uint(p[11:13])
    return dict(
        temperature_c=(-1 if p[3] == 1 else 1) * p[4],
        status_raw=p[5],
        soc_percent=p[6],
        voltage_v=uint(p[7:9]) / 100,
        **motion_fields(a, b),
    )


def history_measurement(record):
    """Decode measurement bits only. Caller must classify event/control records first."""
    if len(record) != 4 or not any(record):
        raise ValueError("Not a measurement record")
    h = record.hex()
    flags = int(h[7], 16)
    return dict(
        voltage_v=int(h[:3], 16) / 100,
        soc_percent=int(h[3:5], 16),
        temperature_c=(-1 if flags & 8 else 1) * int(h[5:7], 16),
        flags_raw=flags,
    )


def charge_result(p):
    if len(p) < 11 or p[:4] != bytes.fromhex("D1550403"):
        raise ValueError("Not final charging result")
    return dict(
        status_raw=p[4],
        no_load_v=uint(p[5:7]) / 100,
        load_v=uint(p[7:9]) / 100,
        ripple_raw=uint(p[9:11]),
        ripple_mv=uint(p[9:11]),
    )


def crank_header(p):
    if len(p) < 12 or p[:3] != bytes.fromhex("D15503") or p[3] == 255:
        raise ValueError("Not cranking data")
    return dict(
        status_raw=p[3],
        voltage_v=uint(p[4:6]) / 100,
        duration_raw=uint(p[6:8]),
        duration_ms=uint(p[6:8]),
        timestamp_raw=uint(p[8:12]),
    )


MAX_HISTORY_RECORDS = 51840


def history_request(record_count: int) -> bytes:
    """Build the nine-byte APK-derived request; no timestamp or state write."""
    if type(record_count) is not int or not 1 <= record_count <= MAX_HISTORY_RECORDS:
        raise ValueError("History record count must be an integer from 1 to 51840")
    return bytes.fromhex("d15505000000") + record_count.to_bytes(3, "big")


def history_range_request(start_offset: int, end_offset: int) -> bytes:
    """Offline Lbg.h range encoder. Nonzero offsets not hardware verified."""
    if (
        type(start_offset) is not int
        or type(end_offset) is not int
        or not 0 <= start_offset < end_offset <= 0xFFFFFF
        or end_offset - start_offset > MAX_HISTORY_RECORDS
    ):
        raise ValueError("Invalid history range")
    return (
        bytes.fromhex("d15505")
        + start_offset.to_bytes(3, "big")
        + end_offset.to_bytes(3, "big")
    )


def version_response(p: bytes) -> dict:
    """Application version mapping; retain unknown fields as raw bytes."""
    if len(p) != 16 or p[:3] != bytes.fromhex("d15501"):
        raise ValueError("Not a version response")
    return {
        "version_candidate": f"{p[3] + p[4] / 10:.1f}",
        "version_response_raw_hex": p.hex(),
    }


if __name__ == "__main__":
    p = bytes.fromhex("d155070015005e053200000000000000")
    assert telemetry(p)["voltage_v"] == 13.30
    assert telemetry(p)["temperature_c"] == 21
    assert telemetry(p)["soc_percent"] == 94
    assert decrypt_notification(encrypt_command(p)) == p
    assert decrypt_notification(
        encrypt_command(bytes.fromhex("d15507"))
    ) == bytes.fromhex("d15507").ljust(16, b"\0")
    assert decrypt_notification(encrypt_command(p) * 2) == p * 2
    q = bytearray(p)
    q[3] = 1
    assert telemetry(q)["temperature_c"] == -21
    assert history_measurement(bytes.fromhex("5325e150"))["voltage_v"] == 13.30
    for bad in (b"", b"\0" * 15):
        try:
            decrypt_notification(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted invalid length")
    print("Offline synthetic checks passed; no live captures used.")
    print("D15507 encrypted:", encrypt_command(bytes.fromhex("d15507")).hex())
    print("D15501 encrypted:", encrypt_command(bytes.fromhex("d15501")).hex())
