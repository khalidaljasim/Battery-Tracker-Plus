"""Persistent polling statistics, independent of Home Assistant."""
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class PollStats:
    restored: bool = False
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

    @classmethod
    def restore(cls, data: dict | None) -> "PollStats":
        """Restore trusted local storage, rejecting invalid or incompatible data."""
        if not isinstance(data, dict):
            return cls()
        try:
            successful = data["successful_polls"]
            failed = data["failed_polls"]
            consecutive = data["consecutive_failures"]
            if any(type(v) is not int or v < 0 for v in (successful, failed, consecutive)):
                raise ValueError("Invalid counters")
            if consecutive > failed:
                raise ValueError("Invalid consecutive failures")
            def parse_time(value):
                if value is None:
                    return None
                result = datetime.fromisoformat(value)
                if result.tzinfo is None:
                    raise ValueError("Naive timestamp")
                return result.astimezone(timezone.utc)
            last_success = parse_time(data["last_success"])
            last_attempt = parse_time(data["last_attempt"])
            outcome = data["last_outcome"]
            if outcome not in ("not_polled", "success", "failed"):
                raise ValueError("Invalid outcome")
            duration = data["last_duration_seconds"]
            if duration is not None:
                import math
                if type(duration) not in (float, int) or not math.isfinite(duration) or duration < 0:
                    raise ValueError("Invalid duration")
            if bool(successful) != bool(last_success) or bool(successful + failed) != bool(last_attempt):
                raise ValueError("Missing timestamp")
            if last_success and last_attempt and last_success > last_attempt:
                raise ValueError("Invalid timestamp order")
            if outcome == "success" and (consecutive or last_success != last_attempt or not successful):
                raise ValueError("Inconsistent success")
            if outcome == "failed" and (not consecutive or not failed):
                raise ValueError("Inconsistent failure")
            if outcome == "not_polled" and successful + failed:
                raise ValueError("Inconsistent initial state")
            return cls(restored=True, successful=successful, failed=failed,
                       consecutive_failures=consecutive, last_success=last_success,
                       last_attempt=last_attempt, last_duration=duration, last_outcome=outcome)
        except (KeyError, TypeError, ValueError, OverflowError):
            return cls()
