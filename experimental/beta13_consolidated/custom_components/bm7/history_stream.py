"""Offline capture primitives for future historical synchronization.

Does not interpret control markers or infer timestamps from packet position.
No BLE commands are issued by this module.
"""
from dataclasses import dataclass, field
from hashlib import sha256

@dataclass
class HistoryCapture:
    max_bytes: int = 262144
    _data: bytearray = field(default_factory=bytearray, init=False)
    _closed: bool = field(default=False, init=False)

    def append(self, plaintext: bytes) -> None:
        """Append decrypted, complete notification blocks without dropping bytes."""
        if self._closed:
            raise ValueError("Capture is closed")
        if not plaintext or len(plaintext) % 16:
            raise ValueError("Expected complete decrypted notification blocks")
        if len(self._data) + len(plaintext) > self.max_bytes:
            raise ValueError("Capture size limit exceeded")
        self._data.extend(plaintext)

    def finish(self) -> bytes:
        """Seal capture; does not assert a complete protocol transfer."""
        self._closed = True
        return bytes(self._data)

    @property
    def size(self) -> int:
        return len(self._data)

def capture_digest(payload: bytes) -> str:
    """Identify identical raw captures; not a measurement or event identifier."""
    return sha256(payload).hexdigest()

def observed_marker_offsets(payload: bytes) -> dict[str, tuple[int, ...]]:
    """Locate candidate markers, including those spanning notification boundaries.

    Occurrences can be accidental matches in measurements. These offsets must
    not be used as authoritative transfer boundaries without framing evidence.
    """
    result = {}
    for marker in ("fefefe", "fffffe", "fffefe"):
        raw = bytes.fromhex(marker)
        result[marker] = tuple(i for i in range(len(payload)-2)
                               if payload[i:i+3] == raw)
    return result
