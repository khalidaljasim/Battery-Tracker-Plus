"""Opt-in experimental GATT capture, never called from normal HA polling.

Pass an already connected Bleak-compatible client. No clock/chemistry writes,
no device state changes requested. History/crank requests are APK-derived;
actual device-side behavior is not hardware validated. Caller owns disconnect.
"""

import asyncio
import itertools
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

from .history import CRANK_CURVE_START, CRANK_HEADER, EMPTY, END, HISTORY_HEADER
from .protocol import (
    decrypt_notification,
    encrypt_command,
    history_range_request,
    history_request,
)

REQUESTS = {
    "history": HISTORY_HEADER,
    "cranking": CRANK_HEADER,
    "version": bytes.fromhex("d15501"),
    "charging_stage_1": bytes.fromhex("d1550401"),
    "charging_stage_2": bytes.fromhex("d1550402"),
    "charging_stage_3": bytes.fromhex("d1550403"),
}


def capture_request(
    kind: str, history_records: int | None = None, *, history_start_offset: int = 0
) -> bytes:
    if kind not in REQUESTS:
        raise ValueError("Unsupported experimental request")
    if type(history_start_offset) is not int or history_start_offset < 0:
        raise ValueError("Invalid history start offset")
    if kind == "history":
        request = history_request(history_records)
        if history_start_offset:
            if history_records > 60 or history_start_offset + history_records > 51840:
                raise ValueError("Experimental offset range exceeds bounded limits")
            return history_range_request(
                history_start_offset, history_start_offset + history_records
            )
        return request
    if history_start_offset:
        raise ValueError("Offset only applies to history")
    if history_records is not None:
        raise ValueError("History record count is only valid for history")
    return REQUESTS[kind]


def validate_raw_offset_probe(kind, history_records, history_start_offset, timeout):
    """Narrow read-only evidence acquisition; never a general guard bypass."""
    if (
        kind != "history"
        or type(history_records) is not int
        or not 1 <= history_records <= 10
        or type(history_start_offset) is not int
        or not 1 <= history_start_offset <= 10
        or not 0 < timeout <= 45
    ):
        raise ValueError(
            "Raw offset observation requires offset/count 1–10 and timeout <=45 seconds"
        )


def saved_frames(report):
    """Check the replay budget and notification ordering before decrypting."""
    frames = report["frames_hex"]
    if sum(len(frame) for frame in frames) > 2097152:
        raise ValueError("Capture exceeds replay limit")
    offsets = report.get("frame_times_ms")
    if offsets is not None and (
        not isinstance(offsets, list)
        or len(offsets) != len(frames)
        or any(type(t) is not int or t < 0 for t in offsets)
        or any(a > b for a, b in itertools.pairwise(offsets))
    ):
        raise ValueError("Invalid capture notification timing")
    return frames, offsets


class CaptureCancelled(asyncio.CancelledError):
    """Cancellation carrying the bounded partial capture after cleanup."""

    def __init__(self, capture):
        super().__init__("Experimental capture cancelled")
        self.capture = capture


@dataclass
class Capture:
    kind: str
    max_bytes: int = 262144
    frames: list[bytes] = field(default_factory=list)
    payload: bytearray = field(default_factory=bytearray)
    outcome: str = "pending"
    invalid_frames: int = 0
    invalid_frame_samples: list[str] = field(default_factory=list)
    frame_times_ms: list[int] = field(default_factory=list)
    _size: int = 0
    _started: bool = False
    requested_records: int | None = None
    advertised_count: int | None = None
    raw_offset_probe: bool = False
    history_start_offset: int = 0
    rejected_notification_bytes: int = 0
    rejected_notification_prefix_hex: str = ""
    rejected_notification_offset_ms: int | None = None

    def feed(self, ciphertext: bytes, elapsed_ms: int = 0) -> None:
        if self.raw_offset_probe and self.outcome != "pending":
            return
        if self.outcome in ("limit", "history_bound_mismatch", "remote_disconnect"):
            return
        if self._size + len(ciphertext) > self.max_bytes or len(self.frames) >= 16384:
            self.rejected_notification_bytes = len(ciphertext)
            remaining = max(0, self.max_bytes - self._size)
            self.rejected_notification_prefix_hex = ciphertext[
                : min(remaining, 256)
            ].hex()
            self.rejected_notification_offset_ms = elapsed_ms
            self.outcome = "limit"
            return
        self._size += len(ciphertext)
        if not ciphertext or len(ciphertext) % 16:
            self.invalid_frames += 1
            if len(self.invalid_frame_samples) < 16:
                self.invalid_frame_samples.append(ciphertext[:256].hex())
            return
        self.frames.append(bytes(ciphertext))
        self.frame_times_ms.append(elapsed_ms)
        # Preserve evidence arriving after a candidate boundary; do not treat
        # those bytes as proven continuation of the same logical record.
        if self.outcome != "pending":
            return
        plain = decrypt_notification(ciphertext)
        header = REQUESTS[self.kind]
        if not self._started:
            if not plain.startswith(header):
                return
            self._started = True
            if self.kind == "version" or self.kind.startswith("charging_stage_"):
                self.payload.extend(plain)
                self.outcome = "response_candidate"
                return
            if self.kind == "cranking":
                self.payload.extend(plain)
                if plain[3] == 255:
                    self.outcome = "no_data_candidate"
                    return
            else:
                # History header includes advertised count; the APK uses
                # separate subsequent notifications for the history data.
                # Keep the whole header in raw frames, not as measurements.
                count = int.from_bytes(plain[3:5], "big")
                self.advertised_count = count
                endpoint_candidate = (
                    self.raw_offset_probe
                    and self.requested_records is not None
                    and count == self.history_start_offset + self.requested_records
                )
                if (
                    self.requested_records is not None
                    and count > self.requested_records
                    and not endpoint_candidate
                ):
                    self.outcome = "history_bound_mismatch"
                    return
                if count == 0:
                    self.outcome = "no_data_candidate"
                return
        elif self.kind == "cranking" and plain.startswith(
            (bytes.fromhex("d15507"), HISTORY_HEADER)
        ):
            # Lo7.run 19a258:01e0–01f0. Retain the raw frame above, but
            # neither append it to the curve nor publish it as fresh data.
            return
        else:
            self.payload.extend(plain)
        if self.kind == "history" and EMPTY in plain:
            # Preserve empty markers and all raw frames. Do not silently drop
            # potential data or assert that an entire transfer is empty.
            pass
        if END in self.payload[-(len(plain) + len(END) - 1):]:
            if self.kind == "cranking" and CRANK_CURVE_START not in self.payload:
                return
            self.outcome = "end_marker_candidate"

    def export(self) -> dict:
        return {
            "kind": self.kind,
            "outcome": self.outcome,
            "frames_hex": [f.hex() for f in self.frames],
            "candidate_payload_hex": self.payload.hex(),
            "invalid_frames": self.invalid_frames,
            "invalid_frame_samples_hex": self.invalid_frame_samples,
            "frame_times_ms": self.frame_times_ms,
            "requested_records": self.requested_records,
            "advertised_count_candidate": self.advertised_count,
            "rejected_notification_bytes": self.rejected_notification_bytes,
            "rejected_notification_prefix_hex": self.rejected_notification_prefix_hex,
            "rejected_notification_offset_ms": self.rejected_notification_offset_ms,
            "hardware_validated": False,
            **(
                {
                    "raw_offset_probe": True,
                    "history_start_offset": self.history_start_offset,
                    "max_retained_bytes": self.max_bytes,
                }
                if self.raw_offset_probe
                else {}
            ),
        }


async def capture_session(
    client,
    kind: str,
    *,
    progress=None,
    explicitly_enabled: bool = False,
    timeout: float = 45,
    max_bytes: int = 262144,
    allow_active_test: bool = False,
    settle_seconds: float = 0,
    history_records: int | None = None,
    history_start_offset: int = 0,
    raw_offset_probe: bool = False,
) -> dict:
    """Subscribe before sending one approved request; bound all waits.

    The candidate end marker is not a proof of complete transfer. No stop or
    additional request is sent automatically. Preserve capture on timeout.
    """
    if not explicitly_enabled:
        raise PermissionError("Experimental capture requires explicit opt-in")
    if kind not in REQUESTS:
        raise ValueError("Unsupported experimental request")
    if kind.startswith("charging_stage_") or allow_active_test:
        raise PermissionError("Use the guided charging action for test stages")
    if not 0 < timeout <= (900 if kind == "history" else 120) or not 16 <= max_bytes <= 1048576:
        raise ValueError("Capture limits out of range")
    if not 0 <= settle_seconds <= 5:
        raise ValueError("Invalid observation settling time")
    if type(raw_offset_probe) is not bool:
        raise ValueError("Invalid raw offset observation flag")
    if raw_offset_probe:
        validate_raw_offset_probe(kind, history_records, history_start_offset, timeout)
    request = capture_request(
        kind, history_records, history_start_offset=history_start_offset
    )
    # Bound retained bytes independently of the device header. Allow
    # twelve bytes per logical record, AES padding, header and limited framing overhead.
    if kind == "history":
        max_bytes = min(max_bytes, 16 + ((12 * history_records + 15) // 16) * 16 + 176)
    capture = Capture(
        kind,
        max_bytes,
        requested_records=history_records,
        raw_offset_probe=raw_offset_probe,
        history_start_offset=history_start_offset,
    )
    done = asyncio.Event()
    armed = False
    started = 0.0
    cleanup_error = None
    transport_error = None
    cancelled = False
    command_started_at = None
    acquisition_ms = None
    cleanup_ms = None

    charge_finals = {}

    last_frame = 0.0

    def callback(_sender, data):
        nonlocal last_frame
        if not armed:
            return
        # Never peel a header-like byte sequence from an open history
        # or waveform payload. Only accept independent notifications.
        if (kind in ("history", "cranking") and len(data) == 16
                and (not capture._started or capture.outcome != "pending")
                and decrypt_notification(data).startswith(REQUESTS["charging_stage_3"])):
            # A standalone final has its own receipt and archive. Appending
            # it after the history terminator also made a valid count fail.
            if len(charge_finals) < 4:
                charge_finals.setdefault(bytes(data).hex(), datetime.now(UTC).isoformat())
            return
        last_frame = time.monotonic()
        capture.feed(bytes(data), round((time.monotonic() - started) * 1000))
        if progress is not None:
            count = capture.advertised_count
            estimate = None
            if count and count <= history_records:
                # Lo7.run 0276–0299 caps in-flight progress at 99.
                estimate = min(99, len(capture.payload) * 100 // (count * 4))
            progress("acquiring", capture._size, estimate)
        if capture.outcome != "pending":
            done.set()

    characteristic = client.services.get_characteristic("FFF3")
    if characteristic is None:
        raise ValueError("Missing FFF3")
    properties = characteristic.properties
    if "write" in properties:
        response = True
    elif "write-without-response" in properties:
        response = False
    else:
        raise ValueError("Unsupported FFF3 properties")
    subscribed = False
    try:
        await asyncio.wait_for(client.start_notify("FFF4", callback), 10)
        subscribed = True
        # Arm just before write so immediate replies are not lost.
        started = time.monotonic()
        command_started_at = datetime.now(UTC).isoformat()
        armed = True
        async with asyncio.timeout(10):
            await client.write_gatt_char(
                characteristic, encrypt_command(request), response=response
            )
        try:
            remaining = max(0, timeout - (time.monotonic() - started))
            deadline = time.monotonic() + remaining
            while not done.is_set():
                if getattr(client, "is_connected", True) is False:
                    capture.outcome = "remote_disconnect"
                    break
                remaining = min(deadline, (last_frame or started) + 45) - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError
                try:
                    await asyncio.wait_for(done.wait(), min(0.25, remaining))
                except TimeoutError:
                    pass
            if (
                capture.outcome
                in ("response_candidate", "end_marker_candidate", "no_data_candidate")
                and settle_seconds
            ):
                await asyncio.sleep(
                    min(settle_seconds, max(0, timeout - (time.monotonic() - started)))
                )
        except TimeoutError:
            capture.outcome = "timeout"
    except asyncio.CancelledError:
        cancelled = True
        capture.outcome = "cancelled"
    except Exception as exc:  # noqa: BLE001 - retain backend failure type with raw evidence
        transport_error = type(exc).__name__
        capture.outcome = "transport_error"
    finally:
        armed = False
        if command_started_at is not None:
            acquisition_ms = round((time.monotonic() - started) * 1000)
        cleanup_started = time.monotonic()
        if subscribed:
            try:
                await asyncio.wait_for(client.stop_notify("FFF4"), 10)
            except asyncio.CancelledError:
                cancelled = True
                capture.outcome = "cancelled"
                cleanup_error = "CancelledError"
            except Exception as exc:  # noqa: BLE001 - retain backend failure type with raw evidence
                cleanup_error = type(exc).__name__
        cleanup_ms = round((time.monotonic() - cleanup_started) * 1000)
    result = {
        **capture.export(),
        "request_hex": request.hex(),
        "history_start_offset": history_start_offset if kind == "history" else None,
        "write_with_response": response,
        "write_properties": list(properties),
        "transport_error": transport_error,
        "notification_cleanup_error": cleanup_error,
        "command_started_at": command_started_at,
        "acquisition_ms": acquisition_ms,
        "notification_cleanup_ms": cleanup_ms,
    }
    if charge_finals:
        result["charge_finals"] = charge_finals
    if cancelled:
        raise CaptureCancelled(result)
    return result
