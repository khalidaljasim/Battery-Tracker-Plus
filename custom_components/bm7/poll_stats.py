"""Persistent polling statistics, independent of Home Assistant."""
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class PollStats:
    successful: int = 0
    failed: int = 0
    consecutive_failures: int = 0
    last_success: datetime | None = None
    last_attempt: datetime | None = None
    last_duration: float | None = None
    last_outcome: str = "not_polled"

    def record(self, success: bool, duration: float, now: datetime | None = None) -> None:
        now = now if now is not None else datetime.now(timezone.utc)
        self.last_attempt = now
        self.last_duration = round(max(0, duration), 3)
        if success:
            self.successful += 1
            self.consecutive_failures = 0
            self.last_success = now
            self.last_outcome = "success"
        else:
            self.failed += 1
            self.consecutive_failures += 1
            self.last_outcome = "failed"

    @property
    def success_rate(self) -> float | None:
        total = self.successful + self.failed
        return round(100 * self.successful / total, 1) if total else None

    @classmethod
    def restore(cls, data: dict) -> "PollStats":
        """Restore previously saved counters without manufacturing a fresh poll."""
        def timestamp(key):
            value = data.get(key)
            if value is None:
                return None
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is None:
                raise ValueError("Timestamp must be timezone-aware")
            return parsed
        counts = [data.get(k, 0) for k in
                  ("successful_polls", "failed_polls", "consecutive_failures")]
        if any(type(n) is not int or n < 0 for n in counts) or counts[2] > counts[1]:
            raise ValueError("Invalid poll counters")
        outcome = data.get("last_outcome", "not_polled")
        if outcome not in ("success", "failed", "not_polled"):
            raise ValueError("Invalid outcome")
        return cls(*counts, timestamp("last_success"), timestamp("last_attempt"),
                   data.get("last_duration_seconds"), outcome)

    def diagnostics(self) -> dict:
        return {
            "successful_polls": self.successful,
            "failed_polls": self.failed,
            "consecutive_failures": self.consecutive_failures,
            "success_rate": self.success_rate,
            "last_success": self.last_success.isoformat() if self.last_success else None,
            "last_attempt": self.last_attempt.isoformat() if self.last_attempt else None,
            "last_duration_seconds": self.last_duration,
            "last_outcome": self.last_outcome,
            "scope": "since_statistics_storage_created",
        }
