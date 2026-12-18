"""Offline framing and history decoding. APK-derived, not hardware verified.

The DEX parser uses a 4-byte measurement, sign bit 3, low-three-bit event
flags, a two-minute nominal step, and additional data following some events.
Do not guess absolute timestamps when a power discontinuity is present.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from .protocol import history_measurement, crank_header

END = bytes.fromhex("fffefe")
CRANK_CURVE_START = bytes.fromhex("fffffe")
EMPTY = bytes.fromhex("fefefe")
HISTORY_HEADER = bytes.fromhex("d15505")
CRANK_HEADER = bytes.fromhex("d15503")


@dataclass(frozen=True)
class Record:
    index: int
    raw_hex: str
    kind: str
    voltage_v: float | None = None
    soc_percent: int | None = None
    temperature_c: int | None = None
    flags: int | None = None
    motion_a_raw: int | None = None
    motion_b_raw: int | None = None
    timestamp: datetime | None = None
    gap_epoch_seconds_raw: int | None = None
    gap_timestamp_candidate: datetime | None = None
    apk_journey_marker_candidate: int | None = None

    @property
    def rapid_acce(self):
        """TripPointBean stores historical extension A directly (1c4378:030f)."""
        return self.motion_a_raw

    @property
    def rapid_dece(self):
        """Historical extension B retains wire order unlike live telemetry."""
        return self.motion_b_raw


@dataclass(frozen=True)
class Trip:
    start: datetime
    end: datetime
    duration_seconds: int


def apk_gap_reference(epoch_seconds, observed_at, local_zone):
    """Lbg;.d 0189–01b5: floor epoch to minute, reject future/equal,
    subtract one minute when local minute is even. Return UTC candidate."""
    if observed_at.utcoffset() is None or local_zone is None:
        raise ValueError("Explicit observation time and app timezone required")
    if type(epoch_seconds) is not int or not 0 < epoch_seconds <= 0x7FFFFFFF:
        raise ValueError("Invalid signed-range gap epoch")
    stamp = datetime.fromtimestamp(epoch_seconds // 60 * 60, timezone.utc)
    if stamp >= observed_at:
        raise ValueError("Gap timestamp is not earlier than observation")
    if stamp.astimezone(local_zone).minute % 2 == 0:
        stamp -= timedelta(minutes=1)
    return stamp


def decode_records(
    payload: bytes,
    *,
    newest_first: bool,
    first_timestamp: datetime | None = None,
    gap_observed_at: datetime | None = None,
) -> tuple[Record, ...]:
    """Parse an explicitly extracted history payload, not raw BLE traffic.

    The optional anchor is caller-supplied and applies to the first physical
    measurement. Explicitly anchored newest-first gaps can rebase time. Motion
    extension records do not consume a two-minute measurement slot.
    """
    if len(payload) % 4:
        raise ValueError("History payload is not aligned to 4-byte records")
    if first_timestamp is not None and first_timestamp.utcoffset() is None:
        raise ValueError("Timestamp anchor must be timezone-aware")
    results = []
    timestamp = (
        first_timestamp.astimezone(timezone.utc)
        if first_timestamp is not None
        else None
    )
    step = timedelta(minutes=-2 if newest_first else 2)
    offset = 0
    while offset < len(payload):
        raw = payload[offset : offset + 4]
        index = offset // 4
        offset += 4
        if raw == bytes(4):
            # App treats all-zero record as a sentinel. Preserve it and refuse
            # to infer a time through it rather than assuming it is a sample.
            results.append(Record(index, raw.hex(), "zero_marker"))
            timestamp = None
            continue
        if raw[:3] in (END, EMPTY, CRANK_CURVE_START):
            results.append(Record(index, raw.hex(), "control_marker"))
            timestamp = None
            continue
        data = history_measurement(raw)
        flags = data["flags_raw"]
        kind = {
            0: "measurement",
            2: "engine_start",
            4: "engine_stop",
            1: "power_gap",
            3: "power_gap_start",
            5: "power_gap_stop",
        }.get(flags & 7, "unknown_flag")
        motion_a = motion_b = None
        if kind == "engine_stop":
            if offset + 4 > len(payload):
                raise ValueError("Engine-stop extension is missing")
            extension = payload[offset : offset + 4]
            offset += 4
            motion_a = int.from_bytes(extension[:2], "big")
            motion_b = int.from_bytes(extension[2:], "big")
            raw += extension
        elif (
            kind in ("power_gap", "power_gap_start", "power_gap_stop")
            and newest_first
            and first_timestamp is not None
            and gap_observed_at is not None
        ):
            if offset + 4 > len(payload):
                raise ValueError("Missing power-gap epoch extension")
            epoch = int.from_bytes(payload[offset : offset + 4], "big")
            corrected = apk_gap_reference(
                epoch, gap_observed_at, first_timestamp.tzinfo
            )
            if timestamp is not None and corrected > timestamp:
                raise ValueError("Gap candidate would reverse history ordering")
            raw += payload[offset : offset + 4]
            offset += 4
            marker = 3
            if kind == "power_gap_stop":
                # Lbg.d: next word is a motion extension iff first u16 < 500.
                if offset + 4 > len(payload):
                    raise ValueError("Missing flag-5 discriminator word")
                motion = payload[offset : offset + 4]
                if int.from_bytes(motion[:2], "big") < 500:
                    motion_a = int.from_bytes(motion[:2], "big")
                    motion_b = int.from_bytes(motion[2:], "big")
                    raw += motion
                    offset += 4
                    marker = 2
            if data["soc_percent"] > 100:
                raise ValueError("Invalid history percentage")
            results.append(
                Record(
                    index,
                    raw.hex(),
                    kind,
                    data["voltage_v"],
                    data["soc_percent"],
                    data["temperature_c"],
                    flags,
                    motion_a_raw=motion_a,
                    motion_b_raw=motion_b,
                    timestamp=corrected,
                    gap_epoch_seconds_raw=epoch,
                    gap_timestamp_candidate=corrected,
                    apk_journey_marker_candidate=marker,
                )
            )
            timestamp = corrected + step
            continue
        elif kind not in ("measurement", "engine_start"):
            # The app's special gap records may consume extra records. We do
            # not guess how many: preserve the remainder as one unresolved span.
            # Lbg;.d 0189–0199 parses the next eight hex digits as seconds,
            # truncates to minutes and converts to milliseconds. Preserve the
            # candidate separately: conditional continuation is unresolved.
            epoch = (
                int.from_bytes(payload[offset : offset + 4], "big")
                if len(payload) - offset >= 4
                else None
            )
            candidate = None
            if (
                kind.startswith("power_gap")
                and epoch is not None
                and 0 < epoch <= 0x7FFFFFFF
            ):
                candidate = datetime.fromtimestamp((epoch // 60) * 60, timezone.utc)
            results.append(
                Record(
                    index,
                    (raw + payload[offset:]).hex(),
                    kind,
                    flags=flags,
                    gap_epoch_seconds_raw=epoch
                    if kind.startswith("power_gap")
                    else None,
                    gap_timestamp_candidate=candidate,
                )
            )
            break
        if data["soc_percent"] > 100:
            raise ValueError("Invalid history percentage")
        results.append(
            Record(
                index,
                raw.hex(),
                kind,
                data["voltage_v"],
                data["soc_percent"],
                data["temperature_c"],
                flags,
                motion_a,
                motion_b,
                timestamp,
            )
        )
        if timestamp is not None:
            timestamp += step
    return tuple(results)


def reconstruct_trips(records: tuple[Record, ...]) -> tuple[Trip, ...]:
    """Pair confirmed, timestamped start/stop markers; never bridge gaps."""
    if not records:
        return ()
    # Reverse the physical order when timestamp evidence indicates newest-first.
    times = [r.timestamp for r in records if r.timestamp is not None]
    chronological = (
        reversed(records) if len(times) > 1 and times[0] > times[-1] else iter(records)
    )
    start = None
    previous = None
    trips = []
    for record in chronological:
        if record.timestamp is None or record.kind not in (
            "measurement",
            "engine_start",
            "engine_stop",
        ):
            start = None
            previous = None
            continue
        if previous is not None and record.timestamp - previous != timedelta(minutes=2):
            start = None
        previous = record.timestamp
        if record.kind == "engine_start":
            start = record.timestamp
        elif record.kind == "engine_stop":
            if start is not None and record.timestamp > start:
                trips.append(
                    Trip(
                        start,
                        record.timestamp,
                        int((record.timestamp - start).total_seconds()),
                    )
                )
            start = None
    return tuple(trips)


def decode_crank_transfer(payload: bytes) -> dict:
    """Decode APK-derived crank header and marker-delimited packed curve.

    Preserve the existing nonzero display curve and the raw packed samples.
    APK 1.4.4 removes only the first zero from its presentation list. Neither
    zero representation is asserted to be a physical voltage. Duration is ms.
    """
    if not payload.startswith(CRANK_HEADER):
        raise ValueError("No cranking header")
    if len(payload) >= 4 and payload[3] == 255:
        return {"no_data": True}
    header = crank_header(payload)
    start = payload.find(CRANK_CURVE_START, 12)
    end = payload.find(END, start + 3) if start >= 0 else -1
    if start < 0 or end < 0:
        raise ValueError("Incomplete cranking curve framing")
    # APK loops over complete 12-bit values; refuse nonzero dangling nibbles.
    packed = payload[start + 3 : end].hex()
    rem = len(packed) % 3
    if rem:
        if any(c != "0" for c in packed[-rem:]):
            raise ValueError("Unresolved trailing curve nibble")
        packed = packed[:-rem]
    values = [int(packed[i : i + 3], 16) for i in range(0, len(packed), 3)]
    if 4095 in values:
        raise ValueError("Unexpected curve control value")
    curve = [v / 100 for v in values if v]
    apk_values = list(values)
    if 0 in apk_values:
        apk_values.remove(0)
    return {
        **header,
        "no_data": False,
        "curve_voltage_v": curve,
        "curve_samples_raw": values,
        "curve_raw_sample_count": len(values),
        "apk_curve_voltage_candidate_v": [v / 100 for v in apk_values],
        "apk_curve_sample_count": len(apk_values),
        "curve_sample_count": len(curve),
        "curve_min_v": min(curve, default=None),
        "curve_max_v": max(curve, default=None),
        "event_timestamp_candidate_utc": datetime.fromtimestamp(
            header["timestamp_raw"], timezone.utc
        ).isoformat()
        if 0 < header["timestamp_raw"] <= 0x7FFFFFFF
        else None,
        "zero_samples_removed": values.count(0),
        "unparsed_header_extension_hex": payload[12:start].hex(),
    }
