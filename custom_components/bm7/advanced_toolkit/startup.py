"""One reviewed startup for a single entry. No account or lock operations."""

import asyncio
import secrets
import time
from datetime import UTC, datetime

from .app_profile import profile_settings
from .session import connected

RESPONSE_SECONDS = 5
SEGMENT_DELAY = 0.5


def _profile(manager):
    saved = manager.app_profile_settings
    if not saved:
        raise ValueError("Review and save a local battery profile first")
    # Rebuild from validated selections. Never dispatch stored raw packets.
    result = profile_settings(
        **{key: saved[key] for key in ("nominal_voltage", "battery_type",
                                      "lead_type", "soc_type", "scene")},
        curve=saved.get("stored_curve_v"),
    )
    if result["confirmation_sha256"] != saved.get("confirmation_sha256"):
        raise ValueError("Saved battery profile needs review")
    return result


class Startup:
    def __init__(self, manager):
        self.manager = manager
        self.review = None

    async def request(self, owner, action, mode, token=None):
        m = self.manager
        if not owner or m._closed or mode not in ("clock", "profile"):
            raise ValueError("Invalid tracker setup request")
        if m.lock.locked() or m.charging.active:
            raise RuntimeError("Tracker busy")
        profile = _profile(m) if mode == "profile" else None
        identity = (owner, mode, profile and profile["confirmation_sha256"])
        if action == "review" and token is None:
            if profile and m.crank_profile() == "ineligible":
                raise ValueError("Profile does not support cranking")
            key = secrets.token_hex(16)
            self.review = (identity, key, time.monotonic() + 90)
            return {
                "token": key, "mode": mode,
                "profile": profile and {k: profile[k] for k in (
                    "nominal_voltage", "application_label", "profile_label", "effective_curve_v", "custom_curve_payload_branch"
                )},
                "last_attempt": (m.configuration_attempt or {}).get("outcome"),
            }
        if action != "apply" or not self.review:
            raise ValueError("Review this tracker first")
        expected, key, expires = self.review
        if identity != expected or key != token or time.monotonic() >= expires:
            raise ValueError("Setup review changed or expired")
        self.review = None
        # No await between consuming approval and acquiring the entry lock.
        async with m.lock:
            if m._closed:
                raise RuntimeError("Tracker unloading")
            m.configuration_attempt = {
                "outcome": "in_progress", "mode": mode,
                "started_at": datetime.now(UTC).isoformat(),
                "configuration_verified": False,
            }
            await m._save()
            outcome = "interrupted_state_unknown"
            try:
                async with m.radio_session("history_sync", 1100), connected(m) as link:
                    outcome = await self._submit(link, profile)
                    if outcome == "profile_response":
                        _, _, crank = await m._sync_on_link(link, scheduled=False)
                        outcome = "profile_response_sync_finished"
                        m.configuration_attempt["crank_outcome"] = crank["capture"]["outcome"]
                        m.configuration_attempt["archive"] = crank.get("test_archive_outcome")
                        m.configuration_attempt["live_return"] = m.last_live_return
            except Exception as exc:
                outcome = ("sync_incomplete" if outcome == "profile_response"
                           else "setup_interrupted_state_unknown")
                m.configuration_attempt["error"] = type(exc).__name__
            finally:
                m.configuration_attempt = {**m.configuration_attempt, "outcome": outcome}
                await m._save()
                m.notify()
            return dict(m.configuration_attempt)

    async def _submit(self, link, profile):
        # Android Lo7.run 02eb and Llv1.l. No automatic retries of state changes.
        link.setup_active = True
        link.auth_status = None
        link.auth_ready.clear()
        await link.send(bytes.fromhex("d15509") + int(time.time()).to_bytes(4, "big"))
        if profile is None:
            return "clock_sent_unverified"
        try:
            await asyncio.wait_for(link.auth_ready.wait(), RESPONSE_SECONDS)
        except TimeoutError:
            return "authorization_missing"
        if link.auth_status != 0:
            return "authorization_denied"
        packets = [bytes.fromhex(value) for value in profile["payload_preview_hex"]]
        if len(packets) == 2:
            await link.send(packets[0])
            await asyncio.sleep(SEGMENT_DELAY)
        if link.auth_status != 0 or self.manager._closed:
            return "authorization_lost"
        # Only a response after the last segment can release preflight.
        link.profile_ready.clear()
        await link.send(packets[-1])
        try:
            await asyncio.wait_for(link.profile_ready.wait(), RESPONSE_SECONDS)
        except TimeoutError:
            return "profile_response_missing"
        link.setup_active = False
        return "profile_response" if link.auth_status == 0 else "authorization_lost"
