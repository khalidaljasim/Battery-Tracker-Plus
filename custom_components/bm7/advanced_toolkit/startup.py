"""One reviewed startup for a single entry. No lock operations."""

import asyncio
import secrets
import time
from datetime import UTC, datetime

from .app_profile import profile_settings
from .authorization import VendorAuthorization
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
        self.last_session = None
        self._provider: VendorAuthorization | None = None
        self.review = None

    def bind_vendor(self, provider: VendorAuthorization):
        """Bind only at runtime. A new binding requires a new user review."""
        if self.manager._closed or self._provider is not None:
            raise RuntimeError("Tracker unavailable or already bound")
        self.review = None
        self._provider = provider

        def remove():
            if self._provider is provider:
                self.unbind_vendor()

        return remove

    def unbind_vendor(self):
        self.review = None
        self._provider = None

    def observations(self):
        """Report a branch input separately from the most recent session."""
        record = self.manager.read("version", candidate=True) or {}
        decoded = (record.get("report") or {}).get("decoded") or {}
        flag = "unknown"
        try:
            raw = bytes.fromhex(decoded.get("version_response_raw_hex", ""))
            if len(raw) == 16 and raw.startswith(bytes.fromhex("d15501")):
                flag = "zero" if raw[5] == 0 else "nonzero"
        except (TypeError, ValueError):
            pass
        return {"cached_version_byte_5": flag, "last_session": self.last_session,
                "provider_available": self._provider is not None}

    async def request(self, owner, action, mode, token=None):
        m = self.manager
        if not owner or m._closed or mode not in ("clock", "profile"):
            raise ValueError("Invalid tracker setup request")
        if m.lock.locked() or m.charging.active:
            raise RuntimeError("Tracker busy")
        profile = _profile(m) if mode == "profile" else None
        provider = self._provider if profile else None
        identity = (owner, mode, profile and profile["confirmation_sha256"], provider)
        if action == "review" and token is None:
            if profile and m.crank_profile() == "ineligible":
                raise ValueError("Profile does not support cranking")
            available = not profile or self._provider is not None
            key = secrets.token_hex(16) if available else None
            self.review = (identity, key, time.monotonic() + 90) if available else None
            return {
                "token": key, "mode": mode, "can_apply": available,
                "observations": self.observations(),
                "profile": profile and {k: profile[k] for k in (
                    "nominal_voltage", "application_label", "profile_label", "effective_curve_v", "custom_curve_payload_branch"
                )},
                "last_attempt": (m.configuration_attempt or {}).get("outcome"),
            }
        if profile and self._provider is None:
            raise ValueError("No supported authorization provider. No tracker changes.")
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
                    outcome = await self._submit(link, profile, provider)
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

    async def _submit(self, link, profile, provider):
        # Android Lo7.run 02eb and Llv1.l. No automatic retries of state changes.
        def current():
            return (provider is not None and self._provider is provider
                    and not self.manager._closed and link.is_connected
                    and provider.address.upper() == link.client.address.upper())

        if profile is not None and not current():
            return "authorization_unavailable"
        await link.send(bytes.fromhex("d15509") + int(time.time()).to_bytes(4, "big"))
        if profile is None:
            return "clock_sent_unverified"
        if not current():
            return "authorization_lost"
        try:
            async with asyncio.timeout(RESPONSE_SECONDS):
                decision = await provider.check_mac()
        except TimeoutError:
            decision = "unavailable"
        self.manager.configuration_attempt["vendor_check"] = decision
        if decision != "approved":
            return "authorization_denied" if decision == "denied" else "authorization_unavailable"
        if not current() or link.auth_seen in ("nonzero", "mixed"):
            return "authorization_lost"
        try:
            async with asyncio.timeout(RESPONSE_SECONDS):
                # Start the reply window only after the connected check succeeds.
                link.auth_status = None
                link.auth_ready.clear()
                link.setup_active = True
                if await provider.authorize_device(link.client, link.version_flag) is not True:
                    return "authorization_denied"
                await link.auth_ready.wait()
        except TimeoutError:
            return "authorization_missing"
        if link.auth_status != 0 or not current():
            return "authorization_denied"
        packets = [bytes.fromhex(value) for value in profile["payload_preview_hex"]]
        if len(packets) == 2:
            await link.send(packets[0])
            await asyncio.sleep(SEGMENT_DELAY)
        if link.auth_status != 0 or not current():
            return "authorization_lost"
        # Only a response after the last segment can release preflight.
        link.profile_ready.clear()
        await link.send(packets[-1])
        try:
            await asyncio.wait_for(link.profile_ready.wait(), RESPONSE_SECONDS)
        except TimeoutError:
            return "profile_response_missing"
        link.setup_active = False
        return "profile_response" if current() and link.auth_status == 0 else "authorization_lost"
